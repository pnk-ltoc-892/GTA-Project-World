"""Stage local terrain material replacements with measured world-space UVs."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack, closing
from io import BytesIO
from pathlib import Path

from pe_interior_terrain import piece_bounds, piece_key, placement_key
from pe_landmass_atlas import write
from pe_prototype_formats import validate_buffers
from pe_road_approach import active_package
from pe_road_geometry import col_triangles, render_triangles
from pe_terrain_material_contacts import render_uv
from pe_world_build import WorldBuild, digest, encoded, file_hash, load
from pe_world_build_export import archive_batch, model_name, pack_model, stable_ids
from pe_world_formats import col, img_directory, ipl
from pe_world_index import open_index
from pe_world_radar import RadarGrid, sample


def fit(root,region,texture):
    analysis=root/'analysis'
    parent=analysis/'phase9c_construction_batch'
    pointer=load(analysis/'active_construction_receipt.json')
    ledger=load(analysis/'construction_backlog.json')
    if ledger['active_installation_receipt']!=pointer['receipt']:
        raise ValueError('Stale installed ledger')
    package=active_package(root,parent,pointer['manifest_sha256'])
    review=analysis/'phase9c_material_review'/package.checksum
    leads=load(review/'terrain_materials.json')
    contacts=load(review/'material_contacts.json')
    index=analysis/'project_eagle_world.sqlite'
    if (contacts['leads_hash']!=file_hash(review/'terrain_materials.json') or contacts['manifest']!=package.checksum
        or leads['index']!=file_hash(index) or leads['manifest']!=package.checksum):
        raise ValueError('Stock controls need regeneration for this installation')
    proposed={k:v for k,v in contacts['contacts'].items() if v['region']==region and v['texture']==texture}
    if not proposed:
        raise ValueError('No measured controls for this region and texture')
    grid=RadarGrid(48000,96)
    pitch=grid.tile_size/256
    qualified={}
    deferred={}
    cache={}
    with closing(open_index(index)) as db:
        for k,v in proposed.items():
            corners=piece_bounds(*piece_key(k if '/' in k else int(k)))
            a,b,c,d=corners
            failures=[]
            if v['grade'] is None or v['grade']>.08:failures.append('grade')
            if len(v['stock_ids'])!=1:failures.append('collision material')
            if v['radar_water'] or v['water_records']:failures.append('water transect')
            if v['radar_max_channel_difference']>24:failures.append('radar transect')
            if db.execute('SELECT 1 FROM water WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=? LIMIT 1',
                          (a,c,b,d)).fetchone():failures.append('water footprint needs clipping')
            color=leads['stock_controls'][v['control']]['radar']
            maximum=0
            for i in range(round(a/pitch),round(c/pitch)):
                for j in range(round(b/pitch),round(d/pitch)):
                    tile,u,w=grid.world_to_tile((i+.5)*pitch,(j+.5)*pitch)
                    if tile not in cache:
                        cache[tile]=db.execute('SELECT payload FROM radar_tile JOIN radar_raster USING(digest) WHERE tile=?',(tile,)).fetchone()[0]
                    rgb=sample(cache[tile],int(256*u),int(256*w))
                    maximum=max(maximum,max(abs(x-y) for x,y in zip(color,rgb)))
            if maximum>24:failures.append('mixed radar footprint')
            if failures:deferred[k]=failures
            else:qualified[k]=v
    if not qualified:
        raise ValueError('No homogeneous dry footprint passed')
    definitions,placements={},{}
    target=analysis/'phase6_working_game'
    def invalid(*args):
        raise ValueError(args)
    for path in package.manifest['coverage']['interiors']['files']:
        raw=package.payloads[path]
        if file_hash(target/path)!=digest(raw):
            raise ValueError('Installed terrain changed')
        if path.endswith('.ipl'):
            for row in ipl(raw,invalid):
                k=str(placement_key(*row.position[:2]))
                if k in qualified:placements[k]=row
        elif path.endswith('.img'):
            for _,name,start,n in img_directory(BytesIO(raw),len(raw)):
                if name.endswith('.col'):
                    payload=raw[start:start+n]
                    for model,_,_,off,_ in col(payload):
                        definitions[model]=col_triangles(payload,off,model)
    dst=review/('region-'+str(region)+'-'+digest(encoded(texture))[:12])
    dst.mkdir(exist_ok=True)
    profiles=Counter((tuple(v['dictionary']),v['stock_ids'][0]) for v in qualified.values())
    if len(profiles)!=1:
        raise ValueError('Separate distinct regional material bindings before fitting')
    source,surface=next(iter(profiles))
    material=dict(dictionary=Path(source[2]).stem,texture=texture,source=list(source),surface=surface,draw_distance=150)
    # Select one world-space projection so adjacent replacements share exact UVs.
    ref=min(qualified,key=lambda k:(qualified[k]['distance_xy'],k))
    uv=qualified[ref]['uv']
    models={}
    max_uv_error=0
    for k,v in qualified.items():
        row=placements[k]
        # COL uses reverse front-face winding relative to the RenderWare mesh.
        faces=[tuple(tuple(a+b for a,b in zip(p,row.position)) for p in (f[0],f[2],f[1]))
               for f in definitions[row.authored_name]]
        points={p for f in faces for p in f}
        residual=max(abs(err-round(err)) for x,y,z in points for (a,b,c),(d,e,f) in zip(uv,v['uv'])
                     for err in [(a-d)*x+(b-e)*y+c-f])
        if residual>.025:
            deferred[k]=['different stock UV alignment']
            continue
        max_uv_error=max(max_uv_error,residual)
        models[k]=(model_name('local-ground-material',[k,texture,source]),row,faces)
    if not models:raise ValueError('No fitted placements')
    with ExitStack() as stack:
        world=WorldBuild(root,parent/'plan.json',parent/'state',stack)
        dependency=world.materials(material)
        with world.db:
            world.db.execute('BEGIN IMMEDIATE')
            ids=stable_ids(world,[name for name,_,_ in models.values()])
        packed=[]
        roster={}
        for k,(name,row,faces) in sorted(models.items()):
            asset=pack_model(name,ids[name],row.position,faces,material,uv_transform=uv)
            _,dff,coldata=asset
            def canonical(fs):
                return sorted(tuple(sorted(tri)) for tri in fs)
            expected=canonical(definitions[row.authored_name])
            if canonical(render_triangles(dff))!=expected or canonical(col_triangles(coldata,0,name))!=expected:
                raise ValueError('Regional replacement moved a terrain vertex')
            def translate(p):
                return tuple(a+b for a,b in zip(p,row.position))
            for tri,decoded in render_uv(dff,translate):
                for x,y,z in tri:
                    if any(abs((a-d)*x+(b-e)*y+c-f)>.0002 for (a,b,c),(d,e,f) in zip(decoded,uv)):
                        raise ValueError('Serialized stock UV disagrees with projected UV')
            packed.append(asset)
            roster[k]=dict(parent_model=row.authored_name,position=row.position,model=name,id=ids[name])
        revision=digest(encoded([package.checksum,material,uv,roster]))
        member='mt'+revision[:10]+'.col'
        archive=archive_batch(packed,member)
        if len(packed)>world.budget['models_per_archive'] or len(archive)>world.budget['archive_bytes']:
            raise ValueError('Partition the regional correction within measured archive capacity')
        validate_buffers(archive,[a[0] for a in packed],member)
        world.stock.source.verify()
    write(dst/'materials.img',archive)
    report=dict(parent=package.checksum,region=region,texture=texture,material=material,dependencies=dependency,
                uv=uv,reference=ref,max_stock_uv_error=max_uv_error,roster=roster,deferred=deferred,
                member=member,archive=digest(archive),revision=revision,status='staged assets; integration pending')
    write(dst/'fit.json',encoded(report))
    return dict(report=str(dst/'fit.json'),qualified=len(roster),deferred=len(deferred),uv_error=max_uv_error)


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--region',type=int,required=True)
    parser.add_argument('--texture',required=True)
    args=parser.parse_args()
    print(fit(Path(__file__).resolve().parents[1],args.region,args.texture))
