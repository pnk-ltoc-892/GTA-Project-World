"""Fit stock-material junction pavement to the surveyed edges of an installed road opening."""
from argparse import ArgumentParser
from contextlib import ExitStack,closing
from pathlib import Path
from math import dist
import json

from pe_asset_registry import open_registry
from pe_landmass_atlas import write
from pe_stock_junction_contacts import stock_meshes
from pe_rail_inventory import TEXTURES as RAIL_TEXTURES
from pe_urban_field import walk_report
from pe_prototype_formats import bounds,col3,validate_buffers
from pe_road_construction import RoadCollisionValidator
from pe_road_geometry import col_triangles,render_triangles
from pe_terrain_engine import area,cross,triangle_overlap,height_at
from pe_world_build import WorldBuild,digest,encoded,file_hash,load
from pe_world_build_export import archive_batch,model_name,pack_model,stable_ids


def stock_intersection(decoded,existing):
    total=peak=0.
    for face in decoded:
        for other in existing:
            if abs(cross(*other))<1e-8:
                continue
            overlap=triangle_overlap(face,other)
            size=area(overlap)
            if size<1e-10:
                continue
            dz=[height_at(p,face)-height_at(p,other) for p in overlap]
            if min(dz)>.15 or max(dz)<-.15:
                continue
            total+=size
            peak=max(peak,max(map(abs,dz)))
    return dict(stock_overlap=total,stock_step=peak)


def crossing_donor(samples,divided=False):
    """Retain striped crossing bands and take the UV scale from the through road."""
    if any(not s for s in samples):
        raise ValueError('Incomplete approach')
    roads=[s for s in samples if s['texture']!='crossing_law']
    if divided and {s['texture'] for s in roads}=={'road2_256','road26_256'}:
        # Use the lane mapping, not the stretched center marking.
        roads=[s for s in roads if s['texture']=='road2_256']
    if not roads or len(roads)==len(samples) or len({s['texture'] for s in roads})!=1:
        raise ValueError('Expected one through road and stock crossings')
    for layer in ('collision_z','render_z'):
        heights=[s[layer] for s in samples]
        if max(heights)-min(heights)>.025:
            raise ValueError('Crossing requires a graded or raised fit')
    return min(roads,key=lambda s:(s['s'],s['placement']))


def separated_crossing(clearance,opening,contact):
    # Conservative design margin for local infill only. No new water crossing.
    measurements=clearance.get('water_clearance',[])
    return (len(contact['placements'])==1 and len(contact['contacts'])==4
            and [r['id'] for r in measurements]==clearance['water'] and bool(measurements)
            and all(r['clearance']>=10 for r in measurements)
            and all(not layer['open_arc_bound'] and layer['max_radial_jump']<.008
                    for layer in opening['layers'].values())
            and all(arm['0'] and arm['0']['s']>0 for arm in contact['contacts'].values()))


def crossing_rim(sectors,level):
    """Terminate flat pavement at short vertical curb returns without ramping up to the lip."""
    for s in sectors:
        a,b=s['a'],s['b']
        if max(abs(p[2]-level) for p in (a,b))<=.025:
            yield tuple(a)
        elif dist(a[:2],b[:2])<.02 and all(.08<p[2]-level<.3 for p in (a,b)):
            yield (*a[:2],level)
        else:
            raise ValueError('Raised boundary requires sidewalk geometry')


def fit(path,street=None,sidewalk=None,*,crossing=None):
    root=Path(__file__).resolve().parents[1]
    analysis=root/'analysis'
    folder=analysis/'phase9c_construction_batch'
    survey=load(path)
    opening_path=path.with_name(path.stem+'-opening.json')
    contact=load(path.with_name(path.stem+'-contacts.json'))
    opening=load(opening_path)
    clearance=load(path.with_name(path.stem+'-clearance.json'))
    live=load(analysis/'active_construction_receipt.json')
    ledger=load(analysis/'construction_backlog.json')
    if (live['receipt']!=ledger['active_installation_receipt'] or survey['manifest']!=live['manifest_sha256']
        or clearance['parent']!=survey['manifest'] or clearance['opening']!=file_hash(opening_path)
        or opening['source']!=file_hash(path) or contact['source']!=file_hash(path)):
        raise ValueError('Junction inputs describe another build')
    ids=contact['placements']
    if clearance['water'] and not (crossing and separated_crossing(clearance,opening,contact)):
        raise ValueError('Unresolved water clearance')
    if (clearance['radar']['water_like'] or not clearance['radar']['native_centers']
        or any(val for layer in clearance['installed_overlap'].values() for val in layer.values())
        or any(r.get('unresolved') or (r['placement'] not in ids and any(r['deck_face_hits'].values())) for r in clearance['stock'])):
        raise ValueError('Resolve the occupied or disputed footprint')
    quant=lambda p:tuple(round(n*128)/128 for n in p)
    center=quant([*survey['origin'][:2],clearance['center_design_z']])
    sectors=opening['layers']['render']['sectors']
    samples=[r for arm in contact['contacts'].values() for r in arm.values()]
    if any(str(r['texture']).lower() in RAIL_TEXTURES for r in samples):
        raise ValueError('Rail surface at junction contact requires a dedicated crossing survey')
    if crossing:
        ref=crossing_donor(samples,any(t.get('branches') for t in survey['traces'].values()))
        points=crossing_rim(sectors,ref['render_z'])
    else:
        points=(s['a'] for s in sectors)
    rim=[]
    for point in points:
        pt=tuple(point)
        if not rim or quant(pt)[:2]!=quant(rim[-1])[:2]:
            rim.append(pt)
    if quant(rim[0])[:2]==quant(rim[-1])[:2]: rim.pop()
    faces=[(center,a,b) for a,b in zip(rim,rim[1:]+rim[:1])]
    if min(cross(*f) for f in faces)<=0:raise ValueError('Quantized outline crosses a radial station')
    RoadCollisionValidator().no_overlaps(faces)
    materials={(r['texture'],r['surface']) for r in samples}
    if len(materials)!=1 and not sidewalk and not crossing:
        raise ValueError('Junction needs a multi-material fit')
    if len({v['surface'] for v in samples})!=1:
        raise ValueError('Resolve per-face collision surface assignments')
    if not crossing:
        pavement=[r for r in samples if r['texture']==street] or [arm['0'] for arm in contact['contacts'].values()]
        ref=min(pavement,key=lambda r:(r['s'],r['placement']))
    texture,surface=crossing or ref['texture'],ref['surface']
    key=model_name('stock-junction',survey['node'])
    sub=path.parent/(survey['node'].replace(':','-')+'-fit')
    sub.mkdir(exist_ok=True)
    with ExitStack() as stack:
        world=WorldBuild(root,folder/'plan.json',folder/'state',stack)
        reg=stack.enter_context(closing(open_registry(analysis/'asset_registry.sqlite',analysis/'project_eagle_world.sqlite')))
        donors=set()
        for ident in ids:
            profile=reg.execute('SELECT detail FROM profile JOIN usage ON profile.key=usage.profile_key WHERE placement_id=?',(ident,)).fetchone()
            donors.add(tuple(json.loads(profile[0])['sources']['txd']['source']))
        if len(donors)!=1:raise ValueError('Inconsistent donor dictionaries')
        source=donors.pop()
        mat=dict(texture=texture,surface=surface,source=source,dictionary=Path(source[2]).stem,draw_distance=150)
        if sidewalk:
            mat['texture']=street
            world.materials(dict(mat,texture=sidewalk))
        dependencies=world.materials(mat)
        with world.db:
            world.db.execute('BEGIN IMMEDIATE')
            ident=stable_ids(world,[key])[key]
        anchor=world._world.execute('SELECT x,y,z FROM placement WHERE id=?',(ref['placement'],)).fetchone()
        # Match the source COL grid at the selected stock approach.
        origin=tuple(b+round((v-b)*128)/128 for v,b in zip(center,anchor))
        if crossing:
            center=(*center[:2],ref['collision_z'])
            faces=[(center,a,b) for a,b in zip(rim,rim[1:]+rim[:1])]
        if sidewalk:
            from pe_stock_curbs import pack_curbs
            model,dff,col=pack_curbs(opening,center,origin,ident,key,mat,sidewalk,ref['uv'])
        else:
            packed=pack_model(key,ident,origin,faces,mat,uv_transform=ref['uv'])
            model,dff,col=packed
            def local(p):return quant(tuple(t-v for t,v in zip(p,origin)))
            boundary=[]
            segments=opening['layers']['collision']['sectors']
            points=crossing_rim(segments,ref['collision_z']) if crossing else (s['a'] for s in segments)
            for point in points:
                v=local(point)
                if not boundary or boundary[-1][:2]!=v[:2]:
                    boundary.append(v)
            if boundary[0][:2]==boundary[-1][:2]:boundary.pop()
            vertices=[local(center),*boundary]
            tris=[(0,i+1,(i+1)%len(boundary)+1) for i in range(len(boundary))]
            support=[tuple(vertices[i] for i in tri) for tri in tris]
            if any(cross(*t)<=0 for t in support):raise ValueError('Collision sector inverted during encoding')
            RoadCollisionValidator().no_overlaps(support)
            col=col3(vertices,tris,key,ident,surface)
            model.update(collision_faces=len(tris),collision_bounds=bounds(vertices),matched_faces=False)
        lighting={}
        if crossing:
            from pe_junction_lighting import nearby_colors,relight
            samples_rgb,evidence=nearby_colors(world,dict(model=model,donor=ref))
            dff,values=relight(dff,origin,samples_rgb)
            lighting['lighting']=dict(evidence,**values)
        archive=archive_batch([(model,dff,col)],key+'.col')
        if len(archive)>world.budget['archive_bytes'] or max(model["faces"],model.get("collision_faces",0))>world.budget['faces_per_model']:
            raise ValueError('Opening exceeds single-model budget')
        checks=validate_buffers(archive,[model],key+'.col')
        world.stock.source.verify()
    def xyz(f):
        return [tuple(n+t for n,t in zip(p,origin)) for p in f]
    residual={}
    layers=[]
    for layer,layer_faces in [('render',render_triangles(dff)),('collision',col_triangles(col,0,key))]:
        ring=opening['layers'][layer]
        decoded=[xyz(f) for f in layer_faces]
        decoded=[f for f in decoded if abs(cross(*f))>1e-8]
        if any(min(p[2] for f in decoded for p in f)-r['water_max']<10
               for r in clearance.get('water_clearance',[])):
            raise ValueError('Decoded deck violates water separation')
        layers.append(decoded)
        # Compare both missing and excess area using disjoint exact source sectors.
        paired=0
        for f in decoded:
            if cross(*f)<0:f=f[::-1]
            for s in ring['sectors']:
                paired+=area(triangle_overlap(f,(center,s['a'],s['b'])))
        residual[layer]=dict(missing=ring['area']-paired,excess=sum(area(f) for f in decoded)-paired)
        sectors=ring['sectors']
        residual[layer]['open_wedge']=sum(area((center,a['b'],b['a']))
            for a,b in zip(sectors,sectors[1:]+sectors[:1])) if ring['open_arc_bound'] else 0.
    stock=stock_meshes(analysis,root,survey,ids,ledger['index_sha256'])
    footprint=sum(map(area,layers[0]))
    for i,layer in enumerate(layers):
        existing=[item[0] for pair in stock.values() for item in pair[i]]
        residual[('render','collision')[i]].update(stock_intersection(layer,existing))
        layer.extend(existing)
    traces={}
    for arm,rails in contact['contacts'].items():
        traces[arm]={}
        for offset,edge in rails.items():
            pos=edge['xy']
            distance=dist(pos,center[:2])
            if distance<.001: raise ValueError('Retained stock pavement at junction center')
            # The outer survey rails can already lie on the far crosswalk.
            # End inside that measured band before a possible raised sidewalk.
            extension=.35 if crossing else 2
            end=[p+(p-c)*extension/distance for p,c in zip(pos,center)]
            start=center[:2]
            if sidewalk and edge['collision_z']>min(r['collision_z'] for r in samples)+.08:
                start=[p-(p-c)*.35/distance for p,c in zip(pos,center)]
                end=[p+(p-c)*.35/distance for p,c in zip(pos,center)]
            traces[arm][offset]=walk_report(start,end,layers,max_gap=.008,max_curb=.025)
    branches={}
    for arm,t in survey['traces'].items():
        if not t.get('branches'):continue
        paths={}
        for node,line in t['branches'].items():
            points=[center[:2],*(p[:2] for p in line)]
            paths[node]=[walk_report(a,b,layers,max_gap=.008,max_curb=.025)
                         for a,b in zip(points,points[1:]) if dist(a,b)>.001]
            if len(paths[node])<2:
                raise ValueError('Incomplete lane fork')
        branches[arm]=paths
    print('Maximum trace gap',max(v['gap'] for arm in traces.values() for v in arm.values()))
    write(sub/'junction.img',archive)
    write(sub/'fit.json',encoded(dict(parent=live['manifest_sha256'],node=survey['node'],model=model,
        dependencies=dependencies,donor=ref,checks=checks,archive=digest(archive),area=footprint,
        water_clearance=clearance.get('water_clearance',[]),branch_traces=branches,**lighting,
        residual=residual,traces=traces,rim=rim,opening=file_hash(opening_path),status='fitted; seam and export qualification pending')))
    print(model['name'],len(faces),footprint,residual)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('survey',type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--curbs',nargs=2)
    mode.add_argument('--crossing')
    args=parser.parse_args()
    fit(args.survey,*(args.curbs or []),crossing=args.crossing)
