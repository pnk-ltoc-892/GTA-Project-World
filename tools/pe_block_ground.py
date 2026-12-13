"""Survey and fill dry stock openings, underpasses and graded terrain fronts."""
from argparse import ArgumentParser
from contextlib import ExitStack, closing
from math import dist,hypot,floor,ceil
from pathlib import Path
from statistics import median
import json

import pe_world_formats as fmt
import pe_underpass_ground as underpass
import pe_graded_front as graded
from pe_asset_registry import open_registry,locator
from pe_cumulative_construction import regional_delta
from pe_junction_lighting import colors,relight
from pe_landmass_atlas import write
from pe_prototype_formats import bounds,col3,validate_buffers
from pe_road_approach import active_package,installed_faces,radar_check,check_occupied
from pe_road_geometry import col_triangles,render_triangles
from pe_stock_junction_fit import stock_intersection
from pe_stock_junction_release import publish
from pe_stock_road_opening import opening
from pe_terrain_material_contacts import collision_surfaces,render_uv
from pe_terrain_engine import triangle_overlap
from pe_urban_field import local_placements,survey_faces,walk_report
from pe_world_build import WorldBuild,encoded,load,digest,file_hash
from pe_world_build_export import archive_batch,instances,model_name,pack_model,stable_ids
from pe_world_build_geometry import Spatial

from collections import Counter,defaultdict
from pe_terrain_engine import area,cross
from pe_world_build_geometry import extent


def loops(faces):
    edges=Counter()
    for f in faces:
        if abs(cross(*f))<1e-6:continue
        for p,q in zip(f,(*f[1:],f[0])):
            edges[tuple(sorted((tuple(p[:2]),tuple(q[:2]))))]+=1
    adj=defaultdict(set)
    for (p,q),n in edges.items():
        if n==1:adj[p].add(q);adj[q].add(p)
    while adj:
        start=min(adj); pending=[start]; comp=set();closed=True
        while pending:
            p=pending.pop()
            if p in comp:continue
            comp.add(p)
            others=adj.pop(p)
            closed &= len(others)==2
            pending.extend(others-comp)
        x,y,u,v=extent(comp)
        if closed and min(u-x,v-y)>12 and all(min(abs(p-x),abs(p-u),abs(q-y),abs(q-v))<.01 for p,q in comp):
            yield (x,y,u,v)


def donor(world,reg,row,finish=None):
    stock=world.stock
    def payload(k):
        asset=stock.rows[row[k]]
        return stock.read(locator(asset,asset['kind'].lstrip('.')))
    origin=[row[k] for k in 'xyz']
    rot=fmt.instance_rotation(tuple(row[k] for k in ('qx','qy','qz','qw')),row['flags'])
    def tr(p):return fmt.transform(p,origin,rot)
    raw=payload('dff_id')
    visual=list(render_uv(raw,tr,with_texture=True))
    solid=collision_surfaces(payload('col_asset'),row['record_offset'],row['col_name'],tr)
    samples=[]
    for frames,geos,atomics,_ in fmt.dff_clumps(raw):
        for frame,mesh in atomics:
            ver,geo=geos[mesh]
            samples.extend((tr(fmt.frame_point(frames,frame if frames else -1,p)),pair)
                for p,pair in zip(fmt.geometry(geo,ver)[0],colors(geo,ver),strict=True))
    if finish:
        visual=[v for v in visual if v[2]==finish]
    pair={color for _,color in samples}
    textures={r[2] for r in visual}
    surfaces={r[1] for r in solid}
    if (not finish and len(pair)!=1) or len(textures)!=1 or len(surfaces)!=1:
        raise ValueError('Select a uniform local ground donor')
    profile=reg.execute('SELECT detail FROM profile JOIN usage ON profile.key=usage.profile_key WHERE placement_id=?',(row['id'],)).fetchone()
    source=json.loads(profile[0])['sources']['txd']['source']
    mat=dict(source=source,dictionary=Path(source[2]).stem,texture=textures.pop(),
             surface=surfaces.pop(),draw_distance=150)
    return mat,visual,samples if finish else pair.pop(),world.materials(mat)


def perimeter_level(box,faces):
    x,y,u,v=box
    levels=[z for f in faces for a,b,z in f if x-.01<=a<=u+.01 and y-.01<=b<=v+.01
            and min(abs(a-x),abs(a-u),abs(b-y),abs(b-v))<.01]
    if not levels:raise ValueError('Missing perimeter heights')
    return median(levels)


def fan(sectors,center):
    return [(center,tuple(s['a']),tuple(s['b'])) for s in sectors]


def merge_scan_cut(sectors):
    """Remove only the artificial eastward split if both sides follow one edge."""
    head,tail=sectors[0],sectors[-1]
    if (dist(head['a'],tail['b'])<1e-6 and
        abs(cross(tail['a'],head['a'],head['b']))<1e-6 and
        min(dist(head['a'],head['b']),dist(tail['a'],tail['b']))<1/128):
        return [*sectors[1:-1],dict(tail,b=head['b'])]
    return sectors


def enclosed_ring(ring,center,collision):
    """Join long curb runs across small stock splits, preserving corner bevels."""
    runs=[s for s in ring['sectors'] if dist(s['a'],s['b'])>.1]
    if len(runs)<4 or ring['open_arc_bound'] or ring['max_radial_jump']>.08 or ring['overlap']>.001:
        raise ValueError('Incomplete stock enclosure')
    points=[]
    for prev,s in zip(runs[-1:]+runs[:-1],runs):
        a,b=prev['b'],s['a']
        if dist(a,b)>.1:raise ValueError('Disconnected curb runs')
        # At a corner take each coordinate from the edge normal to it.
        def normal(edge):
            return int(abs(edge['a'][0]-edge['b'][0])>abs(edge['a'][1]-edge['b'][1]))
        i,j=normal(prev),normal(s)
        if max(abs(s['a'][j]-s['b'][j]),abs(prev['a'][i]-prev['b'][i]))>.01:
            raise ValueError('Needs nonrectangular fit')
        p=[(m+n)/2 for m,n in zip(a,b)]
        if i!=j:p[i],p[j]=a[i],b[j]
        else:p[i]=min((a[i],b[i]),key=lambda n:abs(n-center[i]))
        points.append(p)
    if collision:
        # Fit full-width runs inward on one COL3 grid. Extend a beveled corner
        # only where both incident edges leave space for another grid step.
        x,y,u,v=extent(points)
        sides=[[p[k%2] for p in points if abs(p[k%2]-bound)<.02]
               for k,bound in enumerate((x,y,u,v))]
        right,low=min(sides[2]),max(sides[1])
        left=right-floor((right-max(sides[0]))*128)/128
        high=low+floor((min(sides[3])-low)*128)/128
        if min(right-left,high-low)<12:raise ValueError('Small or inverted enclosure')
        corners=[(left,low),(right,low),(right,high),(left,high)]
        if u-right>.008:
            bevel=next((s for s in runs if abs(s['b'][0]-u)<1e-6 and s['b'][1]>s['a'][1]+1),None)
            if not bevel:raise ValueError('Unresolved east curb')
            start=low+ceil((bevel['a'][1]-low)*128)/128
            if start>=high:raise ValueError('Short bevel')
            corners[2:3]=[(right,start),(right+1/128,high)]
        points=[(*p,center[2]) for p in corners]
        center=(left+round((right-left)*64)/128,low+round((high-low)*64)/128,center[2])
    else:
        points=[tuple(n+(c-n)*.0000003 for n,c in zip(p,center)) for p in points]
    sectors=[dict(a=a,b=b) for a,b in zip(points,points[1:]+points[:1])]
    if any(cross(center,s['a'],s['b'])<=0 for s in sectors):
        raise ValueError('Invalid block winding')
    return sectors,center,runs


def enclosure(world,reg,rows,ids,seed,finish):
    if not finish:raise ValueError('Specify the measured curb texture')
    materials=[donor(world,reg,rows[k],finish) for k in ids]
    mat,_,_,deps=materials[0]
    if any(m!=mat or d!=deps for m,_,_,d in materials):
        raise ValueError('Inconsistent perimeter materials')
    material=(mat,[v for _,vs,_,_ in materials for v in vs],
              [p for _,_,ps,_ in materials for p in ps],deps)
    meshes={k:survey_faces(world.stock,rows[k]) for k in ids}
    x,y,u,v,z=seed
    if not 12<min(u-x,v-y)<=max(u-x,v-y)<200:raise ValueError('Invalid survey window')
    center=((x+u)/2,(y+v)/2,z)
    layers=[];rings=[]
    for i in (0,1):
        faces=[(k,f) for k,pair in meshes.items() for f in pair[i]
               if max(p[0] for p in f)>=x-1 and min(p[0] for p in f)<=u+1
               and max(p[1] for p in f)>=y-1 and min(p[1] for p in f)<=v+1]
        tops=[(k,f) for k,f in faces if all(abs(p[2]-z)<.025 for p in f)]
        ring=opening(center,tops,hypot(u-x,v-y))
        if {s['placement'] for s in ring['sectors']}!=set(ids):
            raise ValueError('Unconfirmed curb placement')
        layers.append([f for k,f in faces])
        rings.append(ring)
    box=extent([s['a'] for r in rings for s in r['sectors']])
    if max(abs(a-b) for a,b in zip(box,seed))>1:raise ValueError('Window misses curb')
    return layers,material,box,rings


def fit(world,road,layers,box,material,installed,enclosed=None):
    x,y,u,v=box
    if not enclosed and max(u-x,v-y)>120:raise ValueError('Needs subdivision')
    mat,visual,pair,deps=material
    initial=((x+u)/2,(y+v)/2,perimeter_level(box,layers[1]))
    rings=[]
    for faces in ([] if enclosed else layers):
        nearby=[(road['id'],f) for f in faces if any(x-12<=p[0]<=u+12 and y-12<=p[1]<=v+12 for p in f)]
        ring=opening(initial,nearby,hypot(u-x,v-y))
        if (ring['open_arc_bound'] or ring['max_radial_jump']>.001 or ring['overlap']>.001 or
            abs(ring['area']-(u-x)*(v-y))>2*(u-x+v-y)/128):
            raise ValueError('Unpaired road perimeter')
        ring['sectors']=merge_scan_cut(ring['sectors'])
        rings.append(ring)
    if enclosed:rings=enclosed
    heights=[s[t][2] for ring in rings for s in ring['sectors'] for t in ('a','b')]
    if max(heights)-min(heights)>.025:raise ValueError('Requires graded block')
    center=(*(a+round((c-a)*128)/128 for c,a in zip(initial,(x,y))),rings[1]['sectors'][0]['a'][2])
    sources={road['id']}
    traces_at=rings[1]['sectors']
    if enclosed:
        sources={s['placement'] for s in traces_at}
        solid,center,traces_at=enclosed_ring(rings[1],(*initial[:2],median(heights)),True)
        visible,_,_=enclosed_ring(rings[0],center,False)
    else:visible,solid=[r['sectors'] for r in rings]
    render=fan(visible,center)
    return export_ground(world,road,layers,box,material,installed,rings,center,render,solid,
                         traces_at,sources,bool(enclosed))


def export_ground(world,road,layers,box,material,installed,rings,center,render,solid,
                  traces_at,sources,enclosed,overhead=None,previous=None,profile=None):
    x,y,u,v=box
    mat,visual,pair,deps=material
    db=world._world
    radar=radar_check(db,render)
    if (not radar['native_centers'] or radar['water_like'] or
        db.execute('SELECT 1 FROM water WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=?',(x,u,y,v)).fetchone()):
        raise ValueError('Disputed water envelope')
    high={r['placement'] for r in overhead or []}
    obstacles=check_occupied(world.stock,[r for r in local_placements(db,box) if r['id'] not in high],render)
    if any(r.get('unresolved') or r['placement'] not in sources and any(r['deck_face_hits'].values()) for r in obstacles):
        raise ValueError('Occupied or unresolved block')
    if previous:
        if previous['model']['texture']!=mat['texture'] or previous['model']['dictionary']!=mat['dictionary']:
            raise ValueError('Front material mismatch')
        pair=tuple(tuple(c) for c in previous['colors'])
    elif overhead is not None:
        visual=[r for r in visual if sum(x-.05<=p[0]<=x+.05 and y-.05<=p[1]<=v+.05 for p in r[0])>=2]
        if not visual:raise ValueError('No western donor projection')
        pair=[(p,c) for p,c in pair if abs(p[2]-center[2])<1]
    elif isinstance(pair,list):
        pair=[(p,color) for p,color in pair if abs(p[2]-center[2])<.025]
        visual=[r for r in visual if all(abs(p[2]-center[2])<.025 for p in r[0])]
        if not visual or not all(any(dist(s['a'],p)<.03 for r in visual for p in r[0])
                                 for s in rings[0]['sectors'][1:]):
            raise ValueError('Material does not follow the measured perimeter')
    uv=previous['uv'] if previous else min(visual,key=lambda row:min(dist(center,p) for p in row[0]))[1]
    name=model_name('block-ground',[road['id'],box])
    ident=stable_ids(world,[name])[name]
    model,dff,_=pack_model(name,ident,center,render,mat,uv_transform=uv)
    if isinstance(pair,list):
        near=[(p,c) for p,c in pair if x-.05<=p[0]<=u+.05 and y-.05<=p[1]<=v+.05]
        if not near:raise ValueError('Missing local lighting')
        pair=tuple(tuple(round(median(c[k][i] for p,c in near)) for i in range(4)) for k in range(2))
        samples=near+[(center,pair)]
        if overhead is not None:
            samples.extend((p,min(near,key=lambda row:dist(row[0],p))[1])
                           for f in render for p in f[1:])
    else:
        samples=[(p,pair) for f in render for p in f]
    dff,lighting=relight(dff,center,samples)
    if previous:
        indexes={}
        faces=[tuple(indexes.setdefault(p,len(indexes)) for p in f) for f in solid]
        verts=[tuple(a-b for a,b in zip(p,center)) for p in indexes]
    else:
        verts=[(0,0,0)]+[tuple(a-b for a,b in zip(s['a'],center)) for s in solid]
        faces=[(0,i+1,(i+1)%len(solid)+1) for i in range(len(solid))]
    count=len(faces)
    col=col3(verts,faces,name,ident,mat['surface'])
    model.update(collision_faces=count,collision_bounds=bounds(verts),matched_faces=False)
    archive=archive_batch([(model,dff,col)],name+'.col')
    if len(archive)>world.budget['archive_bytes'] or max(count,len(render))>world.budget['faces_per_model']:
        raise ValueError('Block exceeds single model limits')
    checks=validate_buffers(archive,[model],name+'.col')
    decoded=[]
    errors=[]
    for i,fs in enumerate((render_triangles(dff),col_triangles(col,0,name))):
        surface=[[tuple(a+b for a,b in zip(p,center)) for p in f] for f in fs]
        ring=rings[i]
        reference=ring['faces'] if previous else fan(ring['sectors'],center)
        paired=sum(area(triangle_overlap(f,q)) for f in surface for q in reference)
        errors.append(dict(missing=ring['area']-paired,excess=sum(map(area,surface))-paired,
                           **stock_intersection(surface,layers[i])))
        limits=dict(missing=(.0001,.004)[i]*2*(u-x+v-y) if enclosed else .001)
        if any(abs(value)>limits.get(key,.001) for key,value in errors[-1].items()):
            raise ValueError('Unmatched block boundary '+str(errors[-1]))
        existing=installed[i] if previous else installed
        if any(area(triangle_overlap(f,q))>1e-7 for f in surface for q in existing.query(f)):
            raise ValueError('Installed surface overlaps block')
        decoded.append(surface)
    combined=[a+list(b) for a,b in zip(decoded,layers)]
    if overhead is not None:
        clearance=[underpass.clearance(a,b) for a,b in zip(decoded,layers)]
        combined=[[f for f in fs if max(p[2] for p in f)<center[2]+2] for fs in combined]
    traces=[]
    if previous:
        traces,slope,residual=graded.validate(decoded,layers,installed,rings[1]['contacts'],
            slope_limit=min(1.,profile['grade']) if profile else .5,normal=bool(profile))
    for s in traces_at:
        p=tuple((a+b)/2 for a,b in zip(s['a'][:2],s['b'][:2]))
        end=tuple(a+(a-b)*.25/dist(p,center[:2]) for a,b in zip(p,center))
        if enclosed:
            dx,dy=[b-a for a,b in zip(s['a'][:2],s['b'][:2])]
            samples=(.025,.5,.975)
            if overhead is not None:
                n=ceil(hypot(dx,dy)/1.5)
                samples=[(j+.5)/n for j in range(n)]
            for t in samples:
                m=[a+t*(b-a) for a,b in zip(s['a'],s['b'])]
                def offset(k):return m[0]+k*dy/hypot(dx,dy),m[1]-k*dx/hypot(dx,dy)
                traces.append(walk_report(offset(-.12),offset(.12),combined,max_gap=.008,max_curb=.025))
        else:traces.append(walk_report(center[:2],end,combined,max_gap=.008,max_curb=.025))
    regions=regional_delta(world.workspace/'analysis',[(name,center,decoded[0],None)],{})
    if abs(sum(sum(r.values()) for r in regions.values())-sum(map(area,decoded[0])))>.001:
        raise ValueError('Unreconciled geography')
    ide=f"objs\r\n{ident}, {name}, {mat['dictionary']}, {mat['draw_distance']}, 0\r\nend\r\n"
    files={name+'.img':archive,name+'.ide':ide.encode('ascii'),name+'.ipl':instances([dict(model,quaternion=(0,0,0,1))])}
    report=dict(model=model,area=rings[1]['area'],regions=regions,bounds=box,road=road['id'],uv=uv,
                lighting=lighting,colors=pair,dependencies=deps,checks=checks,radar=radar,stock=obstacles,
                errors=errors,traces=traces,resource_hashes=sorted(map(digest,files.values())))
    if enclosed:report.update(area=sum(map(area,decoded[1])),stock_rings=rings,roads=sorted(sources))
    if previous:
        report.update(continued=previous['model']['name'],front=rings[1]['front'],max_slope=slope,max_residual=residual,
                      grade='interpolated from installed ground to measured stock edge')
        if profile:
            report.update(material_reference=report.pop('continued'),profile=profile,
                          grade='paired stock edges with 1.5-unit shoulders and a sand embankment')
    if overhead is not None:
        report.update(overhead=overhead,clearance=clearance,front=[s for s in solid if s['front']],
                      grade='interpolated between measured land and curbs, extended to open front')
    return files,report


def stage(root,placement,ground,finish=None,enclosed=None,neighbors=(),window=None,bank=None,between=None):
    a=root/'analysis'
    folder=a/'phase9c_construction_batch'
    live=load(a/'active_construction_receipt.json')
    ledger=load(a/'construction_backlog.json')
    if live['receipt']!=ledger['active_installation_receipt'] or file_hash(a/'project_eagle_world.sqlite')!=ledger['index_sha256']:
        raise ValueError('Stale inventory')
    parent=active_package(root,folder,live['manifest_sha256'])
    out=a/'phase9c_block_ground'/parent.checksum/str(placement)
    if enclosed:out=out/('joined-'+digest(encoded([enclosed,neighbors]))[:12])
    if window:out=out/('underpass-'+digest(encoded([window,neighbors,ground,finish]))[:12])
    if bank:out=out/('bank-'+digest(encoded([bank,neighbors,ground,finish]))[:12])
    if between:out=out/('between-'+digest(encoded([between,neighbors,ground,finish]))[:12])
    out.mkdir(parents=True,exist_ok=True)
    records=dict(parent.manifest['coverage'].get('block_ground',{}))
    texture=next(j for j in load(folder/'plan.json')['jobs'] if j['kind']=='road')['material']['texture']
    overlay=installed_faces(a/'phase6_working_game',parent,texture)
    if not (bank or between):
        installed=Spatial((f for role in overlay.values() for fs in role.values() for f in fs),lambda f:f,size=32)
    resources,reports,failed={},[],[]
    with ExitStack() as stack:
        world=WorldBuild(root,folder/'plan.json',folder/'state',stack)
        stock=world.stock
        db=world._world
        reg=stack.enter_context(closing(open_registry(a/'asset_registry.sqlite',a/'project_eagle_world.sqlite')))
        x,y=db.execute('select x,y from placement where id=?',(placement,)).fetchone()
        rows={r['id']:r for r in local_placements(db,(x-200,y-200,x+200,y+200))}
        road=rows[placement]
        rings=None
        profile=None
        if bank or between:
            spec=bank or between
            entry=records[spec[0]]
            if file_hash(a/entry['evidence'])!=entry['digest']:raise ValueError('Stale ground evidence')
            previous=load(a/entry['evidence'])
            ids=sorted({placement,*neighbors})
            material=donor(world,reg,rows[ground],finish)
            if between:
                profile=graded.paired_grade(material[1],survey_faces(stock,rows[ground])[1])
                layers,rings,center,installed=graded.between(world,ids,list(map(float,between[1:])),overlay,previous)
            else:
                if previous['donor']!=ground:raise ValueError('Expected original ground donor')
                layers,rings,center,installed=graded.survey(world,ids,previous,list(map(float,bank[1:])),overlay)
            boxes=[extent([p for r in rings for f in r['faces'] for p in f])]
        elif window:
            ids=sorted({placement,*neighbors})
            material=donor(world,reg,rows[ground],finish)
            layers,rings,center,overhead=underpass.survey(world,ids,ground,window)
            boxes=[extent([s['a'] for r in rings for s in r['sectors']])]
        elif enclosed:
            ids=sorted({placement,*neighbors})
            if ground!=placement or len(ids)<2:raise ValueError('Use the surrounding roads as donors')
            layers,material,box,rings=enclosure(world,reg,rows,ids,enclosed,finish)
            boxes=[box]
        else:
            material=donor(world,reg,rows[ground],finish)
            layers=survey_faces(stock,road)
            boxes=loops(layers[1])
        for box in boxes:
            try:
                with world.db:
                    world.db.execute('BEGIN IMMEDIATE')
                    if bank or between:
                        files,report=export_ground(world,road,layers,box,material,installed,rings,center,
                            rings[0]['faces'],rings[1]['faces'],[],set(ids),True,previous=previous,profile=profile)
                    elif window:
                        solid=rings[1]['sectors']
                        files,report=export_ground(world,road,layers,box,material,installed,rings,center,
                            fan(rings[0]['sectors'],center),solid,[s for s in solid if not s['front']],
                            {ground,*ids},True,overhead)
                    else:files,report=fit(world,road,layers,box,material,installed,rings)
                    if any(min(box[2],r['bounds'][2])>max(box[0],r['bounds'][0]) and
                           min(box[3],r['bounds'][3])>max(box[1],r['bounds'][1]) for r in reports):
                        raise ValueError('Nested block')
                name=report['model']['name']
                report.update(donor=ground,parent=parent.checksum)
                write(out/(name+'.json'),encoded(report))
                records[name]=dict(model=name,id=report['model']['id'],position=report['model']['position'],
                    area=report['area'],regions=report['regions'],resource_hashes=report['resource_hashes'],
                    evidence=(out/(name+'.json')).relative_to(a).as_posix(),digest=digest(encoded(report)))
                reports.append(report)
                resources.update(files)
                print(name,box,report['area'],report['regions'],flush=True)
            except ValueError as exc:
                failed.append(dict(bounds=box,reason=str(exc)))
                print(box,exc,flush=True)
        stock.source.verify()
        if len(reports)>min(world.budget[k] for k in ('generated_models','generated_instances')):
            raise ValueError('Split the block batch')
    write(out/'survey.json',encoded(dict(parent=parent.checksum,road=placement,ground=ground,
        generated=[r['model']['name'] for r in reports],failed=failed)))
    if not reports:return
    revision=digest(encoded([parent.checksum,reports]))
    return publish(root,parent,live,out,revision,reports,resources,set(),'blocks',block_ground=records)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('road',type=int)
    parser.add_argument('ground',type=int)
    parser.add_argument('--finish')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--enclosed',nargs=5,type=float,metavar=('X','Y','U','V','Z'))
    mode.add_argument('--underpass',nargs=5,type=float,metavar=('X','Y','U','V','Z'))
    mode.add_argument('--bank',nargs=4,metavar=('PARENT','LEFT','RIGHT','NORTH'))
    mode.add_argument('--between',nargs=6,metavar=('REFERENCE','LEFT','RIGHT','SOUTH','AXIS','NORTH'))
    parser.add_argument('--neighbors',nargs='+',type=int,default=[])
    args=parser.parse_args()
    print(stage(Path(__file__).resolve().parents[1],args.road,args.ground,args.finish,args.enclosed,args.neighbors,args.underpass,args.bank,args.between))
