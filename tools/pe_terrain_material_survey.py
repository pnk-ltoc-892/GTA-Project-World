"""Compare installed dry terrain with nearby stock ground on the calibrated radar."""
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from math import dist, floor
from pathlib import Path
from struct import error as StructError

from pe_asset_geometry import mesh_metadata
from pe_asset_registry import open_registry
from pe_interior_terrain import ledger_cells, piece_key, placement_key
from pe_landmass_atlas import inferred_water, write
from pe_prototype_formats import raster_names
from pe_road_approach import active_package
from pe_road_geometry import point_heights
from pe_terrain_engine import cross
from pe_urban import InstalledAssets
from pe_urban_field import local_placements, survey_faces
from pe_world_build import encoded, file_hash, load
from pe_world_formats import img_directory, ipl
from pe_world_index import open_index
from pe_world_radar import RadarGrid, sample
import json


def survey(root):
    analysis = root / 'analysis'
    live = load(analysis / 'active_construction_receipt.json')
    current = load(analysis / 'construction_backlog.json')
    if live['action'] != 'apply' or live['receipt'] != current['active_installation_receipt']:
        raise ValueError('Repair the active construction receipt before the material survey')
    package = active_package(root, analysis/'phase9c_construction_batch', live['manifest_sha256'])
    layer = package.manifest['coverage']['interiors']
    index = analysis/'project_eagle_world.sqlite'
    ledger = analysis/'regional_terrain_ledger.geojson'
    if file_hash(index) != current['index_sha256'] or file_hash(ledger) != current['ledger_sha256']:
        raise ValueError('The source terrain inventory has changed')
    _,owners = ledger_cells(ledger)
    from pe_terrain_boundary_layout import installed_boundary_models
    expected=installed_boundary_models(analysis,layer)
    fitted=defaultdict(set)
    cells, textures = {}, {}
    def invalid(*args):
        raise ValueError(args)
    for entry in package.manifest['files']:
        if entry['path'] not in layer['files']:
            continue
        path = analysis/'phase6_working_game'/entry['path']
        if file_hash(path) != entry['after']:
            raise ValueError(f'Installed resource changed at {path}')
        if path.suffix == '.ipl':
            for row in ipl(path.read_bytes(),invalid):
                key = placement_key(*row.position[:2])
                if key in expected:
                    if row.authored_name in fitted[key]:
                        raise ValueError('Repeated regional terrain part')
                    fitted[key].add(row.authored_name)
                    continue
                if key in cells:
                    raise ValueError(f'Duplicate installed terrain at {key}')
                cells[key] = (row.position, row.authored_name, owners[piece_key(key)[0]])
        elif path.suffix == '.img':
            with path.open('rb') as stream:
                for _,name,offset,length in list(img_directory(stream,path.stat().st_size)):
                    if name.endswith('.dff'):
                        stream.seek(offset)
                        textures[name[:-4]] = mesh_metadata(stream.read(length))['textures']
    if fitted!=expected or len(cells)+len(fitted)!=layer['placements'] or set(textures)!=({v[1] for v in cells.values()} | {m for parts in fitted.values() for m in parts}):
        raise ValueError('The installed placement and model counts disagree')

    radius = 250
    def bucket(x,y):
        return floor(x/radius),floor(y/radius)
    buckets = defaultdict(list)
    for key,(point,_,_) in cells.items():
        buckets[bucket(*point[:2])].append(key)
    nearby = {(a+i,b+j) for a,b in buckets for i in (-1,0,1) for j in (-1,0,1)}
    grid = RadarGrid(48000,96)
    with ExitStack() as stack:
        db = stack.enter_context(closing(open_index(index)))
        reg = stack.enter_context(closing(open_registry(analysis/'asset_registry.sqlite',index)))
        stock = InstalledAssets(root,db,stack)
        rasters, dictionaries = {}, {}
        def rgb_at(x,y):
            address = grid.world_to_tile(x,y)
            if address is None:
                return None
            tile,u,v = address
            if tile not in rasters:
                rasters[tile] = db.execute('SELECT payload FROM radar_tile JOIN radar_raster USING(digest) WHERE tile=?',(tile,)).fetchone()[0]
            return sample(rasters[tile],int(256*u),int(256*v))
        observed = {k:rgb_at(*v[0][:2]) for k,v in cells.items()}
        # Single-material controls give each sampled face an unambiguous stock texture.
        profiles = {}
        for row in reg.execute("SELECT key,detail FROM profile WHERE category='terrain'"):
            profile = json.loads(row['detail'])
            geom = profile['geometry']
            if (geom.get('counts',{}).get('materials')==1 and len(geom.get('textures',[]))==1
                and not geom.get('diagnostics') and profile['sources'].get('txd')):
                profiles[row['key']] = profile
        uses = {row['placement_id']:row['profile_key'] for row in reg.execute('SELECT * FROM usage')
                if row['profile_key'] in profiles}
        xmin = min(p[0][0] for p in cells.values())-radius
        xmax = max(p[0][0] for p in cells.values())+radius
        ymin = min(p[0][1] for p in cells.values())-radius
        ymax = max(p[0][1] for p in cells.values())+radius
        controls, reasons = [], Counter()
        for row in local_placements(db,(xmin,ymin,xmax,ymax)):
            if row['id'] not in uses:
                continue
            profile = profiles[uses[row['id']]]
            if not row['mesh_bounds']:
                continue
            a,b,_,c,d,_ = json.loads(row['mesh_bounds'])
            if not any((i,j) in nearby for i in range(floor(a/radius),floor(c/radius)+1)
                       for j in range(floor(b/radius),floor(d/radius)+1)):
                continue
            source = profile['sources']['txd']['source']
            name = profile['geometry']['textures'][0]
            try:
                if tuple(source) not in dictionaries:
                    dictionaries[tuple(source)] = raster_names(stock.read(source))
                if name.casefold() not in dictionaries[tuple(source)]:
                    reasons['raster absent from bound dictionary'] += 1
                    continue
                render,collision = survey_faces(stock,row)
            except (ValueError,KeyError,TypeError,StructError) as exc:
                reasons[str(exc).split(' for ')[0]] += 1
                continue
            for face in render:
                # Upward, substantial faces with moderate slope make suitable ground controls.
                if cross(*face)<8:
                    continue
                dx,dy,dz = (max(p[i] for p in face)-min(p[i] for p in face) for i in range(3))
                if dz>.5*max(dx,dy):
                    continue
                x,y,z = (sum(p[i] for p in face)/3 for i in range(3))
                a,b = bucket(x,y)
                if (a,b) not in nearby:
                    continue
                rgb = rgb_at(x,y)
                if rgb is None or inferred_water(rgb):
                    continue
                if not any(abs(h-z)<=.15 for h in point_heights(x,y,collision)):
                    continue
                controls.append(dict(placement=row['id'],model=row['label'],xyz=[x,y,z],
                                     radar=rgb,texture=name,dictionary=source))
        stock.source.verify()
    controls.sort(key=lambda p:(p['placement'],p['xyz'],p['texture']))
    best = {}
    for n,control in enumerate(controls):
        x,y,z = control['xyz']
        a,b = bucket(x,y)
        for i in range(a-1,a+2):
            for j in range(b-1,b+2):
                for k in buckets.get((i,j),()):
                    delta = max(abs(u-v) for u,v in zip(observed[k],control['radar']))
                    if delta>24:
                        continue
                    length = dist((x,y),cells[k][0][:2])
                    if length<=radius and (k not in best or (length,delta,n)<best[k]):
                        best[k]=(length,delta,n)
    output = analysis/'phase9c_material_review'/package.checksum
    output.mkdir(exist_ok=True,parents=True)
    report = {}
    for key,(point,model,region) in cells.items():
        report[str(key)] = dict(region=region,installed_model=model,radar=observed[key],
                                nearest_control=best.get(key))
    summary = dict(placements=len(cells)+len(fitted),previously_fitted_boundaries=len(fitted),models=len(textures),controls=len(controls),matched=len(best),
                   candidates_by_texture=dict(Counter(controls[n]['texture'] for _,_,n in best.values())))
    write(output/'terrain_materials.json',encoded(dict(manifest=package.checksum,index=current['index_sha256'],
          ledger=current['ledger_sha256'],scope='Offline material leads. Nearest stock face within 250 units and 24 RGB levels at the radar center. Water continuity, feature boundaries and donor suitability need qualification.',
          models=textures,placements=report,stock_controls=controls,skipped=reasons,summary=summary)))
    return summary


if __name__ == '__main__':
    print(survey(Path(__file__).resolve().parents[1]))
