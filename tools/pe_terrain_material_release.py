"""Carry qualified regional terrain appearance into a reversible cumulative release."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json

from pe_cumulative_construction import append_resources, stage_release, supersede
from pe_interior_terrain import placement_key
from pe_road_approach import active_package
from pe_terrain_material_fit import fit
from pe_world_build import digest, encoded, load
from pe_world_formats import ipl


def bind_styles(files,roster):
    """Change just the model reference in selected IPL rows and retain every position."""
    found=set()
    counts=Counter()
    def invalid(*args):
        raise ValueError(args)
    for path,raw in list(files.items()):
        if not path.endswith('.ipl'):
            continue
        lines=raw.splitlines(keepends=True)
        changed=False
        for row in ipl(raw,invalid):
            key=str(placement_key(*row.position[:2]))
            model=row.authored_name
            if key in roster:
                change=roster[key]
                if key in found or list(row.position)!=change['position']:
                    raise ValueError('Regional terrain override position changed')
                found.add(key)
                if row.authored_name!=change['model'] or row.model!=change['id']:
                    if row.authored_name!=change['parent_model']:
                        raise ValueError('Regional terrain override lost its source geometry')
                    line=row.line-1
                    fields=lines[line].split(b',',2)
                    if int(fields[0])!=row.model or fields[1].strip().decode('ascii')!=row.authored_name:
                        raise ValueError('Could not reproduce installed instance binding')
                    lines[line]=f"{change['id']}, {change['model']},".encode('ascii')+fields[2]
                    changed=True
                model=change['model']
            counts[model]+=1
        if changed:
            result=b''.join(lines)
            for a,b in zip(ipl(raw,invalid),ipl(result,invalid),strict=True):
                if (a.position,a.rotation,a.flags,a.lod)!=(b.position,b.rotation,b.flags,b.lod):
                    raise ValueError('Material override changed an instance transform')
                key=str(placement_key(*a.position[:2]))
                if key in roster and (b.model,b.authored_name)!=(roster[key]['id'],roster[key]['model']):
                    raise ValueError('Material override did not survive serialization')
            files[path]=result
    if found!=roster.keys():
        raise ValueError('Regional terrain override has missing cells')
    return counts


def add_style_resources(files,styles,analysis):
    for style in styles:
        report=load(analysis/style['fit'])
        payload=(analysis/style['fit']).with_name('materials.img').read_bytes()
        if digest(encoded(report))!=style['fit_digest'] or digest(payload)!=report['archive']:
            raise ValueError('Frozen region style changed')
        key='style'+report['revision']
        files[key+'.img']=payload
        material=report['material']
        objects=[f"{row['id']}, {row['model']}, {material['dictionary']}, {material['draw_distance']}, 0"
                 for k,row in sorted(report['roster'].items())]
        files[key+'.ide']='\r\n'.join(['objs',*objects,'end','']).encode('ascii')
        bind_styles(files,report['roster'])


def build(root,region,texture):
    analysis=root/'analysis'
    folder=analysis/'phase9c_construction_batch'
    path=Path(fit(root,region,texture)['report'])
    report=load(path)
    package=active_package(root,folder,report['parent'])
    coverage=package.manifest['coverage']
    layer=coverage['interiors']
    previous_styles=layer.get('styles',[])
    for established in previous_styles:
        if load(analysis/established['fit'])['roster'].keys() & report['roster'].keys():
            raise ValueError('Reconcile overlapping appearance revisions before replacing a regional style')
    style=dict(fit=path.relative_to(analysis).as_posix(),fit_digest=digest(encoded(report)))
    before=package.payloads['data/gta.dat']
    prior={p:digest(b) for p,b in package.payloads.items() if p!='data/gta.dat'}
    revision=digest(encoded([package.checksum,style]))
    files={}
    append_resources(files,{p:package.payloads[p] for p in prior if p not in layer['files']},revision)
    terrain={p:package.payloads[p] for p in layer['files']}
    add_style_resources(terrain,[style],analysis)
    counts=bind_styles(terrain,report['roster'])
    if any(r['parent_model'] not in counts for r in report['roster'].values()):
        raise ValueError('Repack unused source models before this style batch')
    if sum(counts.values())!=layer.get('instance_count',layer['placements']) or len(counts)!=layer['models']+len(report['roster']):
        raise ValueError('Cumulative terrain inventory changed unexpectedly')
    paths=append_resources(files,terrain,revision)
    files['data/gta.dat']=supersede(before,prior,files)
    pointer=load(analysis/'active_construction_receipt.json')
    new=dict(coverage,previous=package.checksum,parent_receipt=pointer['receipt'],batch='materials-'+revision[:12],
             interiors=dict(layer,files=paths,models=len(counts),styles=[*previous_styles,style]))
    baseline=json.loads(package.baseline)
    baseline['parent_release']=dict(manifest=package.checksum,revision=package.manifest['world_revision'],resources=prior)
    deps={tuple(v['source']):v for v in baseline['dependencies']}
    for v in report['dependencies']:
        if deps.setdefault(tuple(v['source']),v)!=v:
            raise ValueError('Regional material dependency changed')
    baseline['dependencies']=list(deps.values())
    return stage_release(root,path.parent/'cumulative',analysis/'phase6_working_game',revision,new,encoded(baseline),before,files)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--region',required=True,type=int)
    parser.add_argument('--texture',required=True)
    args=parser.parse_args()
    print(build(Path(__file__).resolve().parents[1],args.region,args.texture))
