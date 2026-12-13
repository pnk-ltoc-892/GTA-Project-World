"""Build the streaming scenes for regional material pieces against an installed parent."""
from collections import Counter, defaultdict
from pathlib import Path

from pe_interior_terrain import placement_key
from pe_landmass_atlas import write
from pe_prototype_formats import validate_buffers
from pe_road_approach import active_package
from pe_world_build import digest, encoded, load
from pe_world_build_export import instances
from pe_world_formats import ide, ipl


def bind_boundaries(folder,fit,budget,resources):
    members = defaultdict(list)
    model_ids = {}
    files = {}
    for archive in fit['archives']:
        data = (folder/archive['file']).read_bytes()
        models = archive['models']
        if digest(data)!=archive['sha256'] or len(data)>budget['archive_bytes'] or len(models)>budget['models_per_archive']:
            raise ValueError('Changed or oversized terrain archive')
        validate_buffers(data,models,Path(archive['file']).stem+'.col')
        definitions=['objs']
        for model in models:
            name,ident=model['name'],model['id']
            if name in model_ids or ident in model_ids.values():
                raise ValueError('Duplicate regional model')
            model_ids[name]=ident
            members[tuple(model['position'])].append(model)
            definitions.append(f"{ident}, {name}, {model['dictionary']}, {model['draw']}, 0")
        files[archive['file']]=data
        files[Path(archive['file']).stem+'.ide']='\r\n'.join([*definitions,'end','']).encode('ascii')
    def invalid(*args):
        raise ValueError(args)
    for path,raw in resources.items():
        if path.endswith('.ide'):
            for _,_,ident,name,_,_ in ide(raw,invalid):
                if ident in model_ids.values() or name in model_ids:
                    raise ValueError('Boundary model conflicts with an existing definition')
    changed={}
    accounted=set()
    inherited=Counter()
    for path,raw in resources.items():
        if not path.endswith('.ipl'):
            continue
        old=list(ipl(raw,invalid))
        if not any(row.position in members for row in old):
            inherited.update(row.authored_name for row in old)
            continue
        rows=[]
        for row in old:
            parts=members.get(row.position)
            if parts:
                key=str(placement_key(*row.position[:2]))
                if key in accounted or fit['cells'][key]['parent']!=row.authored_name:
                    raise ValueError('Source terrain differs from fitted geometry')
                accounted.add(key)
                refs=[(m['id'],m['name']) for m in parts]
            else:
                refs=[(row.model,row.authored_name)]
                inherited[row.authored_name]+=1
            if row.flags or row.lod!=-1:
                raise ValueError('Unexpected terrain flags or LOD')
            rows.extend(dict(id=i,name=n,position=row.position,quaternion=row.rotation) for i,n in refs)
        limit=budget['instances_per_ipl']
        changed[path]=[]
        for start in range(0,len(rows),limit):
            name=f"{Path(path).stem}-{start//limit}.ipl"
            payload=instances(rows[start:start+limit])
            if [(r.model,r.authored_name,r.position,r.rotation) for r in ipl(payload,invalid)]!=[
                (r['id'],r['name'],r['position'],r['quaternion']) for r in rows[start:start+limit]]:
                raise ValueError('Serialized placement mismatch')
            files[name]=payload
            changed[path].append(name)
    if accounted!=fit['cells'].keys() or sum(map(len,members.values()))!=len(model_ids):
        raise ValueError('Incomplete scene replacement')
    if any(not inherited[cell['parent']] for cell in fit['cells'].values()):
        raise ValueError('An existing model needs removal from the streaming roster')
    if files.keys() & resources.keys():
        raise ValueError('Boundary output path collision')
    return files,changed,inherited,model_ids


def prepare(root):
    analysis = root/'analysis'
    pointer = load(analysis/'active_construction_receipt.json')
    parent = analysis/'phase9c_construction_batch'
    package = active_package(root,parent,pointer['manifest_sha256'])
    if load(analysis/'construction_backlog.json')['active_installation_receipt'] != pointer['receipt']:
        raise ValueError('Stale installed ledger')
    folder = analysis/'phase9c_material_review'/package.checksum
    output = folder/'boundary_layout'
    output.mkdir(exist_ok=True)
    fit = load(folder/'boundary_meshes.json')
    if fit['parent'] != package.checksum:
        raise ValueError('Fitted terrain belongs to another build')
    budget = load(parent/'plan.json')['budget']
    layer=package.manifest['coverage']['interiors']
    resources={p:package.payloads[p] for p in layer['files']}
    files,changed,inherited,model_ids=bind_boundaries(folder,fit,budget,resources)
    for name,data in files.items():
        write(output/name,data)
    result=dict(parent=package.checksum,cells=len(fit["cells"]),components=len(model_ids),replace=changed,
                expected_instances=sum(inherited.values())+len(model_ids),
                files={name:digest(data) for name,data in files.items()})
    write(output/'layout.json',encoded(result))
    print(result['cells'],result['components'],result['expected_instances'],len(changed),sum(map(len,changed.values())))


def installed_boundary_models(analysis,layer):
    expected=defaultdict(set)
    for reference in layer.get('boundaries',[]):
        raw=(analysis/reference['path']).read_bytes()
        if digest(raw)!=reference['sha256']:
            raise ValueError('Changed regional boundary record')
        import json
        for archive in json.loads(raw)['archives']:
            for model in archive['models']:
                key=placement_key(*model['position'][:2])
                expected[key].add(model['name'])
    return dict(expected)


def apply_bindings(resources,folder,fit,budget):
    files,replaced,inherited,models=bind_boundaries(folder,fit,budget,resources)
    for path in replaced:
        del resources[path]
    resources.update(files)
    return sum(inherited.values())+len(models),len(models)


def stage(root):
    import json
    from pe_cumulative_construction import append_resources, stage_release, supersede
    analysis=root/'analysis'
    base=analysis/'phase9c_construction_batch'
    live=load(analysis/'active_construction_receipt.json')
    pkg=active_package(root,base,live['manifest_sha256'])
    folder=analysis/'phase9c_material_review'/pkg.checksum
    fit=load(folder/'boundary_meshes.json')
    if fit['parent']!=pkg.checksum or load(analysis/'construction_backlog.json')['active_installation_receipt']!=live['receipt']:
        raise ValueError('Stale terrain parent')
    coverage=pkg.manifest['coverage']
    layer=coverage['interiors']
    ref=dict(path=(folder/'boundary_meshes.json').relative_to(analysis).as_posix(),sha256=digest(encoded(fit)))
    revision=digest(encoded([pkg.checksum,ref]))
    prior={p:digest(v) for p,v in pkg.payloads.items() if p!='data/gta.dat'}
    files={}
    append_resources(files,{p:pkg.payloads[p] for p in prior if p not in layer['files']},revision)
    terrain={p:pkg.payloads[p] for p in layer['files']}
    instances,models=apply_bindings(terrain,folder,fit,load(base/'plan.json')['budget'])
    if instances!=layer.get('instance_count',layer['placements'])-len(fit['cells'])+models:
        raise ValueError('Incorrect cumulative terrain instance count')
    paths=append_resources(files,terrain,revision)
    before=pkg.payloads['data/gta.dat']
    files['data/gta.dat']=supersede(before,prior,files)
    new=dict(coverage,previous=pkg.checksum,parent_receipt=live['receipt'],batch='materials-'+revision[:12],
        interiors=dict(layer,files=paths,instance_count=instances,models=layer['models']+models,
                       boundaries=[*layer.get('boundaries',[]),ref]))
    baseline=json.loads(pkg.baseline)
    baseline['parent_release']=dict(manifest=pkg.checksum,revision=pkg.manifest['world_revision'],resources=prior)
    return stage_release(root,folder/'boundary_layout'/'cumulative',analysis/'phase6_working_game',revision,
                         new,encoded(baseline),before,files)


if __name__=='__main__':
    from argparse import ArgumentParser
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--stage',action='store_true')
    root=Path(__file__).resolve().parents[1]
    if parser.parse_args().stage:
        print(stage(root))
    else:
        prepare(root)
