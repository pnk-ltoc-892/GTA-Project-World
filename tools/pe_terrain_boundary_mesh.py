"""Fit mixed regional ground footprints to the two installed planes of each cell."""
from collections import Counter,defaultdict
from contextlib import ExitStack
from io import BytesIO
from math import gcd
from pathlib import Path

from pe_interior_terrain import placement_key
from pe_landmass_atlas import write
from pe_prototype_formats import validate_buffers
from pe_terrain_engine import area,cross,height_at
from pe_terrain_material_contacts import render_uv
from pe_road_approach import active_package
from pe_urban_geometry import intersect_convex,rect
from pe_world_build import WorldBuild,encoded,digest,file_hash,load
from pe_world_build_export import archive_batch,model_name,pack_model,stable_ids
from pe_world_formats import img_directory,ipl


def check_edges(groups,planes,pitch):
    # Compare elementary edge segments so a long edge also matches shorter neighbors.
    edges=defaultdict(list)
    for triangles in groups.values():
        for face in triangles:
            for first,last in zip(face,(*face[1:],face[0])):
                x,y=(round(v/pitch) for v in first[:2])
                u,v=(round(w/pitch) for w in last[:2])
                dx,dy=u-x,v-y
                steps=gcd(abs(dx),abs(dy))
                for n in range(steps):
                    def vertex(i):
                        return (x+i*dx//steps,y+i*dy//steps,round((first[2]+(last[2]-first[2])*i/steps)*32768))
                    a,b=vertex(n),vertex(n+1)
                    edges[tuple(sorted((a[:2],b[:2])))].append((a,b))
    corners=[p for plane,_ in planes for p in plane]
    xs,ys=zip(*(p[:2] for p in corners))
    bounds=[{round(min(values)/pitch),round(max(values)/pitch)} for values in (xs,ys)]
    for (a,b),links in edges.items():
        outer=any(a[i]==b[i] and a[i] in bounds[i] for i in range(2))
        if outer and len(links)==1:continue
        if outer or len(links)!=2 or links[0]!=links[1][::-1]:
            raise ValueError('Open, overlapping or height-mismatched terrain edge')
    return len(edges)


def fit(root):
    analysis=root/'analysis'
    pointer=load(analysis/'active_construction_receipt.json')
    parent=analysis/'phase9c_construction_batch'
    package=active_package(root,parent,pointer['manifest_sha256'])
    if load(analysis/'construction_backlog.json')['active_installation_receipt']!=pointer['receipt']:
        raise ValueError('Changed construction ledger')
    folder=analysis/'phase9c_material_review'/package.checksum
    mask=load(folder/'boundary_masks.json')
    if mask['manifest']!=package.checksum:
        raise ValueError('Stale terrain boundaries')
    pitch=mask['pitch']
    selected={k:v for k,v in mask['rows'].items() if v['counts'].get('connected')}
    profiles={}
    layer=package.manifest['coverage']['interiors']
    for style in layer['styles']:
        path=analysis/style['fit']
        if file_hash(path)!=style['fit_digest']:raise ValueError('Changed stock fit')
        contacts=load(path.parent.parent/'material_contacts.json')['contacts']
        for k in load(path)['deferred']:
            profiles[k]=contacts[k]
    original=next(j['material'] for j in load(parent/'plan.json')['jobs'] if j['kind']=='terrain')
    meshes,rows={},{}
    def invalid(*args):raise ValueError(args)
    for path in layer['files']:
        raw=package.payloads[path]
        if file_hash(analysis/'phase6_working_game'/path)!=digest(raw):raise ValueError('Installed resource changed')
        if path.endswith('.ipl'):
            for row in ipl(raw,invalid):
                k=str(placement_key(*row.position[:2]))
                if k in selected:rows[k]=row
        elif path.endswith('.img'):
            for _,name,offset,size in img_directory(BytesIO(raw),len(raw)):
                if name.endswith('.dff'):meshes[name[:-4]]=raw[offset:offset+size]
    if selected.keys()!=rows.keys():raise ValueError('Missing installed terrain')
    parts=[]
    report={}
    with ExitStack() as stack:
        world=WorldBuild(root,parent/'plan.json',parent/'state',stack)
        for k,maskrow in selected.items():
            row=rows[k]
            origin=row.position
            profile=profiles[k]
            if len(profile['stock_ids'])!=1:raise ValueError('Ambiguous stock surface')
            source=profile['dictionary']
            stock=dict(original,source=source,texture=profile['texture'],dictionary=Path(source[2]).stem,surface=profile['stock_ids'][0])
            world.materials(stock)
            groups=defaultdict(list)
            measured=Counter()
            error=0.
            planes=list(render_uv(meshes[row.authored_name],lambda p:tuple(a+b for a,b in zip(p,origin))))
            if len(planes)!=2:raise ValueError('Expected two installed source planes')
            for i,j,u,v,label in maskrow['rectangles']:
                box=rect(i*pitch,j*pitch,u*pitch,v*pitch)
                for idx,(plane,_) in enumerate(planes):
                    polygon=intersect_convex([p[:2] for p in plane],box)
                    for t in range(1,len(polygon)-1):
                        xy=(polygon[0],polygon[t],polygon[t+1])
                        if abs(cross(*xy))<1e-8:continue
                        if cross(*xy)<0:raise ValueError('Reversed terrain winding')
                        face=[]
                        for x,y in xy:
                            z=height_at((x,y),plane)
                            pt=tuple(round(a*128)/128 for a in (x,y,z))
                            if max(abs(pt[0]-x),abs(pt[1]-y))>1e-6:raise ValueError('Unrepresentable boundary XY')
                            error=max(error,abs(pt[2]-z))
                            face.append(pt)
                        groups[label,idx].append(face)
                        measured[label]+=area(face)
            expected=maskrow['counts']['connected']*pitch**2
            if abs(measured['stock candidate']-expected)>1e-5 or abs(sum(measured.values())-sum(area(p) for p,_ in planes))>1e-5:
                raise ValueError('Material areas do not reconcile')
            report[k]=dict(position=origin,parent=row.authored_name,areas=measured,max_z_delta=error,
                           verified_edges=check_edges(groups,planes,pitch))
            for (label,idx),faces in groups.items():
                use_stock=label=='stock candidate'
                uv=profile['uv'] if use_stock else planes[idx][1]
                name=model_name('regional-boundary',[k,label,idx,package.checksum])
                parts.append((name,origin,faces,stock if use_stock else original,uv))
        with world.db:
            world.db.execute('BEGIN IMMEDIATE')
            ids=stable_ids(world,[p[0] for p in parts])
        packed=[pack_model(n,ids[n],origin,faces,mat,uv_transform=uv) for n,origin,faces,mat,uv in parts]
        if any(m['faces']>world.budget['faces_per_model'] for m,_,_ in packed):raise ValueError('Model exceeds face budget')
        archives=[]
        for start in range(0,len(packed),world.budget['models_per_archive']):
            group=packed[start:start+world.budget['models_per_archive']]
            member='mb'+package.checksum[:10]+str(start)+'.col'
            archive=archive_batch(group,member)
            if len(archive)>world.budget['archive_bytes']:raise ValueError('Archive exceeds byte budget')
            validate_buffers(archive,[m for m,_,_ in group],member)
            filename=member[:-4]+'.img'
            write(folder/filename,archive)
            archives.append(dict(file=filename,sha256=digest(archive),models=[m for m,_,_ in group]))
        world.stock.source.verify()
    write(folder/'boundary_meshes.json',encoded(dict(parent=package.checksum,cells=report,archives=archives)))
    print(len(rows),len(packed),sum(m['faces'] for m,_,_ in packed),len(archives),max(v['max_z_delta'] for v in report.values()))


if __name__=='__main__':
    fit(Path(__file__).resolve().parents[1])
