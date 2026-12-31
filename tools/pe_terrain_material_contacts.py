"""Measure local stock UVs, collision surfaces and grade to installed terrain."""
from collections import Counter
from contextlib import ExitStack, closing
from io import BytesIO
from math import ceil, dist
from pathlib import Path
from struct import iter_unpack, unpack_from
import json

import pe_world_formats as fmt
from pe_asset_registry import locator
from pe_interior_terrain import piece_bounds, piece_key, placement_key
from pe_landmass_atlas import inferred_water, write
from pe_prototype_formats import col_materials
from pe_road_approach import active_package
from pe_road_geometry import col_triangles, inside, point_heights
from pe_terrain_engine import cross
from pe_urban import InstalledAssets
from pe_urban_field import local_placements
from pe_world_build import encoded, file_hash, load
from pe_world_index import open_index
from pe_world_radar import RadarGrid, sample
from pe_where import game as game_folder


def transform_uv(face, uv):
    """Affine world-XY to stock UV mapping on a nonvertical triangle."""
    a,b,c = face
    determinant = cross(a,b,c)
    if abs(determinant)<1e-8:
        raise ValueError('Vertical face has no world-XY texture mapping')
    result = []
    for u,v,w in zip(*uv):
        dx = ((v-u)*(c[1]-a[1])-(w-u)*(b[1]-a[1]))/determinant
        dy = ((b[0]-a[0])*(w-u)-(c[0]-a[0])*(v-u))/determinant
        result.append((dx,dy,u-dx*a[0]-dy*a[1]))
    return result


def material_textures(geo):
    material_list=fmt.child(geo,8)
    info=fmt.child(material_list,1)
    count=unpack_from('<I',info)[0]
    if len(info)!=4+4*count:
        raise ValueError('Invalid stock material reference list')
    materials=iter(mat for kind,_,mat in fmt.chunks(material_list) if kind==7)
    textures=[]
    for (ref,) in iter_unpack('<i',info[4:]):
        if ref==-1:
            mat=next(materials,None)
            if mat is None: raise ValueError('Missing stock material')
            tex=fmt.child(mat,6)
            name=fmt.child(tex,2) if tex is not None else None
            textures.append(fmt.name(name) if name is not None else None)
        elif 0<=ref<len(textures):
            textures.append(textures[ref])
        else:
            raise ValueError('Invalid shared stock material')
    if next(materials,None) is not None: raise ValueError('Unreferenced stock material')
    return textures


def draw_mesh(geo):
    extension=fmt.child(geo,3)
    return fmt.child(extension,0x50e) if extension is not None else None


def draw_faces(geo,triangles,textures):
    """Yield each draw independently, preserving stock passes on duplicated faces."""
    mesh=draw_mesh(geo)
    if mesh is None:
        yield from triangles
        return
    yield from mesh_faces(mesh,triangles,textures)


def mesh_faces(mesh,triangles,textures):
    flags,groups,total=unpack_from('<3I',mesh)
    if flags not in (0,1) or len(mesh)!=12+groups*8+total*4:
        raise ValueError('Unsupported stock Bin Mesh layout')
    cursor=12
    used=Counter()
    for _ in range(groups):
        count,material=unpack_from('<2I',mesh,cursor)
        cursor+=8
        if material>=len(textures) or cursor+count*4>len(mesh) or (not flags and count%3):
            raise ValueError('Invalid stock draw group')
        indices=unpack_from(f'<{count}I',mesh,cursor)
        cursor+=count*4
        for start in range(0,count-2,1 if flags else 3):
            key=tuple(sorted(indices[start:start+3]))
            if len(set(key))<3:continue
            used[key]+=1
            a,b,c=indices[start:start+3]
            if flags and start%2:a,b=b,a
            yield b,a,material,c
    for b,a,_,c in triangles:
        key=tuple(sorted((a,b,c)))
        if len(set(key))<3:continue
        if not used[key]:raise ValueError('Stock draw group disagrees with geometry')
        used[key]-=1
    if cursor!=len(mesh) or any(used.values()):raise ValueError('Incomplete stock draw coverage')


def material_faces(geo,triangles,textures):
    """Require unambiguous materials for UV transfer in original triangle order."""
    triangles=list(triangles)
    mesh=draw_mesh(geo)
    if mesh is None:
        return triangles
    assignments={}
    for b,a,material,c in mesh_faces(mesh,triangles,textures):
        key=tuple(sorted((a,b,c)))
        if assignments.setdefault(key,material)!=material and textures[assignments[key]]!=textures[material]:
            raise ValueError('Ambiguous duplicate stock draw face')
    result=[]
    for b,a,_,c in triangles:
        key=tuple(sorted((a,b,c)))
        if len(set(key))==3:result.append((b,a,assignments[key],c))
    return result


def render_uv(raw, transform, *, with_texture=False):
    for frames,geos,atomics,_ in fmt.dff_clumps(raw):
        for frame,mesh in atomics:
            version,geo = geos[mesh]
            body,flags,count,vertices,_,start = fmt.geometry_layout(geo,version)
            sets = (flags>>16)&255 or (2 if flags&128 else 1 if flags&4 else 0)
            if not sets or flags&0x01000000:
                raise ValueError('Stock ground has no readable texture coordinates')
            pos = start-8*sets*vertices
            uv = list(iter_unpack('<2f',body[pos:pos+8*vertices]))
            points = [transform(fmt.frame_point(frames,frame if frames else -1,p))
                      for p in fmt.geometry(geo,version)[0]]
            textures=material_textures(geo) if with_texture else None
            triangles=iter_unpack('<4H',body[start:start+count*8])
            if with_texture:
                triangles=material_faces(geo,triangles,textures)
            for b,a,material,c in triangles:
                tri = tuple(points[i] for i in (a,b,c))
                if cross(*tri)>1e-8:
                    result=tri,transform_uv(tri,[uv[i] for i in (a,b,c)])
                    yield (*result,textures[material]) if with_texture else result


def collision_surfaces(raw,offset,name,transform):
    faces = col_triangles(raw,offset,name)
    return [(tuple(transform(p) for p in f),material) for f,material in
            zip(faces,col_materials(raw,offset),strict=True)]


def closest_xy(point,face):
    if next(point_heights(*point,[face]),None) is not None:
        return point
    choices = []
    for a,b in zip(face,(*face[1:],face[0])):
        dx,dy = b[0]-a[0],b[1]-a[1]
        t = max(0,min(1,((point[0]-a[0])*dx+(point[1]-a[1])*dy)/(dx*dx+dy*dy)))
        choices.append((a[0]+t*dx,a[1]+t*dy))
    return min(choices,key=lambda xy:dist(xy,point))


def survey(root):
    analysis = root/'analysis'
    pointer = load(analysis/'active_construction_receipt.json')
    ledger = load(analysis/'construction_backlog.json')
    if ledger['active_installation_receipt']!=pointer['receipt']:
        raise ValueError('Stale terrain ledger')
    package = active_package(root,analysis/'phase9c_construction_batch',pointer['manifest_sha256'])
    output = analysis/'phase9c_material_review'/package.checksum
    survey_path = output/'terrain_materials.json'
    leads = load(survey_path)
    index = analysis/'project_eagle_world.sqlite'
    if leads['manifest']!=package.checksum or leads['index']!=file_hash(index):
        raise ValueError('Material leads disagree with the active release')
    selected = {k:v for k,v in leads['placements'].items() if v['nearest_control']}
    layer = package.manifest['coverage']['interiors']
    origin,meshes = {},{}
    def invalid(*args):
        raise ValueError(args)
    for entry in package.manifest['files']:
        path = game_folder(root)/entry['path']
        if entry['path'] not in layer['files']:
            continue
        if file_hash(path)!=entry['after']:
            raise ValueError('Installed terrain changed')
        if path.suffix=='.ipl':
            for row in fmt.ipl(path.read_bytes(),invalid):
                key = str(placement_key(*row.position[:2]))
                if key in selected:
                    if selected[key]['installed_model']!=row.authored_name:
                        raise ValueError('Changed terrain binding')
                    origin[key]=row.position
        elif path.suffix=='.img':
            raw = path.read_bytes()
            for _,name,off,size in fmt.img_directory(BytesIO(raw),len(raw)):
                if name.endswith('.col'):
                    col = raw[off:off+size]
                    for model,_,_,offset,_ in fmt.col(col):
                        meshes[model]=collision_surfaces(col,offset,model,lambda p:p)
    rows,donors,rasters = {},{},{}
    grid = RadarGrid(48000,96)
    with ExitStack() as stack:
        db = stack.enter_context(closing(open_index(index)))
        stock = InstalledAssets(root,db,stack)
        for key,lead in selected.items():
            control = leads['stock_controls'][lead['nearest_control'][2]]
            ident=control['placement']
            if ident not in donors:
                x,y,_ = control['xyz']
                row = next(r for r in local_placements(db,(x,y,x,y)) if r['id']==ident)
                rot = fmt.instance_rotation(tuple(row[k] for k in ('qx','qy','qz','qw')),row['flags'])
                def transform(p):
                    return fmt.transform(p,[row[k] for k in 'xyz'],rot)
                def payload(k):
                    asset=stock.rows[row[k]]
                    return stock.read(locator(asset,asset['kind'].lstrip('.')))
                donors[ident] = (list(render_uv(payload('dff_id'),transform)),
                                 collision_surfaces(payload('col_asset'),row['record_offset'],row['col_name'],transform))
            faces,cols=donors[ident]
            # Restrict to the face that supplied the published radar/height control.
            ref=control['xyz']
            face,uv=min(faces,key=lambda v:dist(ref,tuple(sum(t)/3 for t in zip(*v[0]))))
            if dist(ref,tuple(sum(t)/3 for t in zip(*face)))>1e-4:
                raise ValueError('The observed donor face could not be reproduced')
            x,y,z=origin[key]
            q=closest_xy((x,y),face)
            # Step one centimetre toward the face interior to avoid a shared-edge ambiguity.
            f=min(1,.01/max(dist(q,ref[:2]),1e-9))
            q=tuple(a+f*(b-a) for a,b in zip(q,ref[:2]))
            h=next(point_heights(*q,[face]))
            stock_ids=sorted({mat for tri,mat in cols for height in point_heights(*q,[tri]) if abs(height-h)<=.15})
            a,b,c,d=piece_bounds(*piece_key(key if '/' in key else int(key)))
            scale=max(abs(q[0]-x)/((c-a)/2),abs(q[1]-y)/((d-b)/2),1)
            ex,ey=x+(q[0]-x)/scale,y+(q[1]-y)/scale
            hits=[(v+z,mat) for tri,mat in meshes[lead['installed_model']] for v in point_heights(ex-x,ey-y,[tri])]
            if not hits or len({round(v,5) for v,_ in hits})!=1:
                raise ValueError('Installed terrain boundary has no unique collision height')
            eh=hits[0][0]
            gap=dist((ex,ey),q)
            water_candidates=list(db.execute('SELECT id,polygon FROM water WHERE maxx>=? AND minx<=? AND maxy>=? AND miny<=?',
                                 (min(ex,q[0]),max(ex,q[0]),min(ey,q[1]),max(ey,q[1]))))
            polygons=[(i,json.loads(poly)) for i,poly in water_candidates]
            mask=set()
            radar_water=0
            count=max(1,ceil(gap))
            radar_delta=0
            for i in range(count+1):
                xx,yy=ex+(q[0]-ex)*i/count,ey+(q[1]-ey)*i/count
                tile,u,v=grid.world_to_tile(xx,yy)
                if tile not in rasters:
                    rasters[tile]=db.execute('SELECT payload FROM radar_tile JOIN radar_raster USING(digest) WHERE tile=?',(tile,)).fetchone()[0]
                rgb=sample(rasters[tile],int(256*u),int(256*v))
                radar_water+=inferred_water(rgb)
                radar_delta=max(radar_delta,max(abs(val-ctr) for val,ctr in zip(rgb,control['radar'])))
                mask.update(j for j,poly in polygons if inside(xx,yy,poly))
            rows[key]=dict(region=lead['region'],control=lead['nearest_control'][2],placement=ident,
                           texture=control['texture'],uv=uv,dictionary=control['dictionary'],stock_ids=stock_ids,
                           installed_ids=sorted({m for _,m in hits}),installed_edge=[ex,ey,eh],stock_point=[*q,h],
                           distance_xy=gap,grade=abs(h-eh)/gap if gap>1e-6 else None,
                           radar_max_channel_difference=radar_delta,radar_water=radar_water,water_records=sorted(mask))
        stock.source.verify()
    write(output/'material_contacts.json',encoded(dict(manifest=package.checksum,leads_hash=file_hash(survey_path),
        scope='Nearest point on the observed stock face to the tile, with collision and a one-unit-spaced transect. Other stock faces may lie closer. Terrain infill and game suitability require separate footprint checks.',contacts=rows)))
    return dict(contacts=len(rows),stock_surfaces=dict(Counter(str(v['stock_ids']) for v in rows.values())))


if __name__=='__main__':
    print(survey(Path(__file__).resolve().parents[1]))
