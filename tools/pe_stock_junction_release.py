"""Append an independently fitted stock junction to the reversible cumulative game build."""
from argparse import ArgumentParser
from pathlib import Path
from contextlib import ExitStack
from io import BytesIO
import json

from pe_cumulative_construction import append_resources,regional_delta,stage_release,supersede
from pe_prototype_formats import validate_buffers
from pe_road_approach import active_package
from pe_stock_junction_fit import fit
from pe_world_build import WorldBuild,digest,encoded,load
from pe_world_formats import img_directory
from pe_road_geometry import render_triangles
from pe_prototype_formats import img
from pe_world_build_export import instances
from pe_where import game as game_folder


def change_finish(root,parent,node,texture):
    analysis=root/'analysis'
    record=parent.manifest['coverage']['stock_junctions'][node]
    path=analysis/record['fit']
    report=load(path)
    raw=(path.parent/'junction.img').read_bytes()
    if digest(encoded(report))!=record['fit_digest'] or digest(raw)!=report['archive'] or digest(raw) not in record['resource_hashes']:
        raise ValueError('Changed junction evidence')
    model=report['model']
    if len(model.get('textures',[]))>1:
        raise ValueError('Preserve curb material groups during finish changes')
    source=next(v['source'] for v in report['dependencies'] if v['source'][3]=='txd')
    base=analysis/'phase9c_construction_batch'
    lighting=texture=='@lighting'
    if lighting:
        texture=model['texture']
    with ExitStack() as stack:
        world=WorldBuild(root,base/'plan.json',base/'state',stack)
        world.materials(dict(source=source,dictionary=model['dictionary'],texture=texture))
        if lighting:
            from pe_junction_lighting import nearby_colors,relight
            samples,evidence=nearby_colors(world,report)
        world.stock.source.verify()
    # Rebuild the DFF with the original vertex order, normals and UVs.
    from pe_world_build_export import pack_model
    members=[(name,raw[offset:offset+length]) for _,name,offset,length in img_directory(BytesIO(raw),len(raw))]
    (dff_name,original),(col_name,col)=members
    pos=model['position']
    faces=[[tuple(v+t for v,t in zip(pt,pos)) for pt in f] for f in render_triangles(original)]
    mat=dict(texture=texture,dictionary=model['dictionary'],surface=model['surface'],draw_distance=model['draw'])
    if lighting:
        dff,values=relight(original,pos,samples)
        report['lighting']=dict(evidence,**values)
    else:
        if 'lighting' in report:
            raise ValueError('Preserve the measured lighting during texture revision')
        _,dff,_=pack_model(model['name'],model['id'],pos,faces,mat,uv_transform=report['donor']['uv'])
    if render_triangles(dff)!=render_triangles(original):
        raise ValueError('Material revision moved a pavement vertex')
    archive=img([(dff_name,dff),(col_name,col)])
    updated=dict(model,texture=texture)
    checks=validate_buffers(archive,[updated],col_name)
    output=path.parent/('finish-'+digest(encoded([parent.checksum,texture,lighting]))[:12])
    output.mkdir(exist_ok=True)
    report=dict(report,model=updated,archive=digest(archive),checks=checks,parent=parent.checksum,
                status='material correction with inherited collision',original_fit=record['fit'])
    from pe_landmass_atlas import write
    write(output/'junction.img',archive)
    write(output/'fit.json',encoded(report))
    return output,report


def prepare(root,parent,path,texture,curbs,crossing):
    analysis=root/'analysis'
    survey=load(path)
    node=survey['node']
    directory=path.parent/(node.replace(':','-')+'-fit')
    previous=parent.manifest['coverage']
    junctions=previous.get('stock_junctions',{})
    removed=set()
    if texture:
        directory,report=change_finish(root,parent,node,texture)
        removed=set(junctions[node]['resource_hashes'])
    else:
        if node in junctions: raise ValueError('Junction already installed')
        fit(path,*(curbs or []),crossing=crossing)
        report=load(directory/'fit.json')
    if report['parent']!=parent.checksum: raise ValueError('Stale fitted parent')
    model=report['model']
    archive=(directory/'junction.img').read_bytes()
    if digest(archive)!=report['archive']: raise ValueError('Junction archive changed')
    validate_buffers(archive,[model],model['name']+'.col')
    # A missing angular sector contributes no stock surface. Only credit a
    # bounded weld when decoded geometry also passes direct stock intersection.
    budgets=[('render',.025),('collision',.025)] if curbs else [('render',.01),('collision',.25)]
    for layer,limit in budgets:
        error=report['residual'][layer]
        if crossing and (error['stock_overlap']>.001 or error['stock_step']>.025 or
                         max(abs(error[k]) for k in ('missing','excess'))>.001):
            raise ValueError('Flat crossing does not match the surveyed opening')
        wedge=error.get('open_wedge',0) if curbs else 0
        if curbs and (error['stock_overlap']>limit or
                      error['stock_step']>(.025 if layer=='collision' else .15)):
            raise ValueError('Stock intersection exceeds the seam budget')
        missing_limit=(.0001 if wedge else .00001) if curbs and layer=='collision' else .01
        if abs(error['missing'])>missing_limit or abs(error['excess']-wedge)>limit:
            raise ValueError('Junction boundary exceeds the measured fit tolerance')
    name=model['name']
    ide=f"objs\r\n{model['id']}, {name}, {model['dictionary']}, {model['draw']}, 0\r\nend\r\n"
    resources={name+'.img':archive,name+'.ide':ide.encode('ascii'),
               name+'.ipl':instances([dict(model,quaternion=(0,0,0,1))])}
    from pe_terrain_engine import area
    offset,length=next((o,n) for _,member,o,n in img_directory(BytesIO(archive),len(archive))
                       if member==name+'.dff')
    faces=[[tuple(x+y for x,y in zip(p,model['position'])) for p in f]
           for f in render_triangles(archive[offset:offset+length]) if area(f)>5e-9]
    regions=regional_delta(analysis,[(name,model['position'],faces,None)],{})
    record=dict(model=name,id=model['id'],area=sum(map(area,faces)),position=model['position'],
                regions=regions,resource_hashes=sorted(map(digest,resources.values())),
                fit=(directory/'fit.json').relative_to(analysis).as_posix(),fit_digest=digest(encoded(report)))
    print(node,regions)
    return directory,report,resources,removed,record


def stage(path,texture=None,curbs=None,crossing=None,additional=()):
    root=Path(__file__).resolve().parents[1]
    analysis=root/'analysis'
    path=path.resolve()
    additional=[s.resolve() for s in additional]
    if not all(p.is_relative_to(analysis/'phase9c_primary_route_surveys') for p in (path,*additional)):
        raise ValueError('Use construction surveys under analysis')
    pointer=load(analysis/'active_construction_receipt.json')
    parent=active_package(root,analysis/'phase9c_construction_batch',pointer['manifest_sha256'])
    previous=parent.manifest['coverage']
    junctions=dict(previous.get('stock_junctions',{}))
    if additional and not crossing and texture!='@lighting':
        raise ValueError('Only flat crossings support grouped staging')
    resources,removed,reports,boxes={},set(),[],[]
    for source in sorted([path,*additional]):
        directory,report,items,drop,record=prepare(root,parent,source,texture,curbs,crossing)
        model=report['model']
        # Reject even a bounding-box contact between independent jobs.
        box=[(min(model[k][i] for k in ('bounds','collision_bounds'))+v,
              max(model[k][i+3] for k in ('bounds','collision_bounds'))+v)
             for i,v in enumerate(model['position'][:2])]
        if any(all(a<=d and c<=b for (a,b),(c,d) in zip(box,prior)) for prior in boxes):
            raise ValueError('Joint construction requires a shared seam survey')
        if items.keys() & resources.keys() or any(r['model']['id']==model['id'] for r in reports):
            raise ValueError('Repeated junction resource or model ID')
        boxes.append(box)
        resources.update(items)
        removed.update(drop)
        reports.append(report)
        junctions[report['node']]=record
    revision=digest(encoded([parent.checksum,*reports]))
    if additional:
        directory=analysis/'phase9c_primary_route_surveys'/parent.checksum/('crossings-'+revision[:12])
    return publish(root,parent,pointer,directory,revision,reports,resources,removed,'junction',
                   stock_junctions=junctions)


def publish(root,parent,pointer,directory,revision,reports,resources,removed,kind,water=None,swapped=None,regional=None,built=None,unlisted=(),**updates):
    """Carry the verified parent and independent local resources into a single rollback unit.

    unlisted: original placement lists to load no longer, because regional holds a copy of them.
    swapped: new bytes for region files the parent already has. regional: new region files, recorded under built.
    """
    swapped=swapped or {}
    analysis=root/'analysis'
    previous=parent.manifest['coverage']
    files={}
    assets={p:digest(v) for p,v in parent.payloads.items() if p not in ('data/gta.dat','data/water.dat')}
    layer=previous['interiors']
    grown=previous.get('regions',{}).get('files',[])
    append_resources(files,{p:parent.payloads[p] for p in assets if p not in layer['files'] and p not in grown and assets[p] not in removed},revision)
    if grown:
        if set(swapped)-set(grown): raise ValueError('Only region files can be swapped')
        carried=append_resources(files,{p:swapped.get(p,parent.payloads[p]) for p in grown},revision)
        carried+=append_resources(files,regional or {},revision)
        updates.setdefault('regions',dict(previous['regions'],files=carried,built={**previous['regions']['built'],**(built or {})}))
    append_resources(files,resources,revision)
    paths=append_resources(files,{p:parent.payloads[p] for p in layer['files']},revision)
    before=parent.payloads['data/gta.dat']
    files['data/gta.dat']=supersede(before,assets,files)
    for path in unlisted:  # original placement lists that a copy in regional takes the place of
        line=b'IPL '+path.replace('/','\\').encode()
        lines=files['data/gta.dat'].splitlines(keepends=True)
        left=[v for v in lines if v.strip().upper()!=line.upper()]
        if len(left)!=len(lines)-1: raise ValueError(f'Original list is not registered once: {path}')
        files['data/gta.dat']=b''.join(left)
    if water:  # (installed bytes, new bytes)
        files['data/water.dat']=water[1]
    baseline=json.loads(parent.baseline)
    baseline['parent_release']=dict(manifest=parent.checksum,revision=parent.manifest['world_revision'],resources=assets)
    deps={tuple(v['source']):v for v in baseline['dependencies']}
    for item in (v for r in reports for v in r['dependencies']):
        if deps.setdefault(tuple(item['source']),item)!=item: raise ValueError('Stock material dependency changed')
    baseline['dependencies']=list(deps.values())
    if pointer!=load(analysis/'active_construction_receipt.json'):
        raise ValueError('Installation changed during staging')
    cover=dict(previous,previous=parent.checksum,parent_receipt=pointer['receipt'],batch=kind+'-'+revision[:12],
               interiors=dict(layer,files=paths),**updates)
    return stage_release(root,directory/'cumulative',game_folder(analysis.parent),revision,cover,encoded(baseline),before,files,
                         water[0] if water else None)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('survey',type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--texture')
    mode.add_argument('--relight',dest='texture',action='store_const',const='@lighting')
    mode.add_argument('--curbs',nargs=2)
    mode.add_argument('--crossing')
    parser.add_argument('--additional',nargs='+',type=Path,default=[])
    args=parser.parse_args()
    print(stage(args.survey,args.texture,args.curbs,args.crossing,args.additional))
