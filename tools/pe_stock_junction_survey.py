"""Sample installed stock surfaces across every published arm of a junction."""
from argparse import ArgumentParser
from collections import defaultdict
from contextlib import ExitStack, closing
from math import ceil, dist, floor, isfinite
from pathlib import Path

from pe_landmass_atlas import write
from pe_road_approach import active_package
from pe_road_geometry import point_heights
from pe_urban import InstalledAssets
from pe_urban_field import local_placements, survey_faces
from pe_world_build import encoded, file_hash, load
from pe_world_index import open_index


def survey(root,node,reach=45,*,probe=0):
    analysis=root/'analysis'
    folder=analysis/'phase9c_construction_batch'
    pointer=load(analysis/'active_construction_receipt.json')
    ledger=load(analysis/'construction_backlog.json')
    if ledger['active_installation_receipt']!=pointer['receipt']:
        raise ValueError('Stale construction ledger')
    package=active_package(root,folder,pointer['manifest_sha256'])
    graph_path=folder/load(folder/'plan.json')['graph']['path']
    index=analysis/'project_eagle_world.sqlite'
    if file_hash(graph_path)!=ledger['graph_sha256'] or file_hash(index)!=ledger['index_sha256']:
        raise ValueError('Survey inputs differ from the installed ledger')
    if not isfinite(reach) or reach<=0:
        raise ValueError('Reach must be finite and positive')
    if not isfinite(probe) or not 0<=probe<=10:
        raise ValueError('Contact probes are limited to ten units')
    graph=load(graph_path)
    origin=next(n['xyz'] for n in graph['nodes'] if n['id']==node)
    arms={}
    traces={}
    adjacency=defaultdict(dict)
    coords={n['id']:n['xyz'] for n in graph['nodes']}
    for edge in graph['edges']:
        a,b=edge['from'],edge['to']
        line=edge['centerline']
        if dist(line[-1][:2],coords[a][:2])<dist(line[0][:2],coords[a][:2]):
            line=line[::-1]
        adjacency[a][b]=line
        adjacency[b][a]=line[::-1]
    for other,segment_line in adjacency[node].items():
        line=list(segment_line)
        previous,current=node,other
        seen={node,other}
        length=sum(dist(a[:2],b[:2]) for a,b in zip(line,line[1:]))
        while length<reach and len(adjacency[current])==2:
            nxt=next(n for n in adjacency[current] if n!=previous)
            if nxt in seen: break
            seen.add(nxt)
            extension=adjacency[current][nxt]
            if dist(extension[0][:2],line[-1][:2])>.01:
                raise ValueError('Published arm has a disconnected segment')
            line.extend(extension[1:])
            length+=sum(dist(a[:2],b[:2]) for a,b in zip(extension,extension[1:]))
            previous,current=current,nxt
        if dist(line[0][:2],origin[:2])>.01:
            raise ValueError('Published arm misses junction')
        # Only extend measurement lines. Keep every actual branch for lane validation.
        probe_info={}
        if probe and length<reach and len(adjacency[current])>2 and len(line)>=2:
            a,b=line[-2:]
            size=dist(a[:2],b[:2])
            if not size:raise ValueError('Cannot project a zero-length branch')
            extra=min(probe,reach-length)
            line.append([v+(v-u)*extra/size for u,v in zip(a[:2],b[:2])])
            probe_info=dict(measured_extension=extra,graph_distance=length,
                            branches={n:pts for n,pts in adjacency[current].items() if n!=previous})
        samples=[]
        travelled=0
        for a,b in zip(line,line[1:]):
            length=dist(a[:2],b[:2])
            if not length: continue
            ux,uy=(b[0]-a[0])/length,(b[1]-a[1])/length
            segment=min(length,reach-travelled)
            for i in range(ceil(segment/2)+1):
                s=min(segment,i*2)
                for offset in (-6,-3,0,3,6):
                    samples.append(dict(s=travelled+s,offset=offset,xy=[a[0]+ux*s-uy*offset,a[1]+uy*s+ux*offset],hits=[]))
            travelled+=segment
            if travelled>=reach: break
        arms[other]=samples
        traces[other]=dict(last_node=current,sampled_distance=travelled,last_degree=len(adjacency[current]),reached_node=bool(probe_info) or length==0 or dist(samples[-3]['xy'],coords[current][:2])<.01,**probe_info)
    if len(arms)<3: raise ValueError('Select a published junction')
    points=[p for arm in arms.values() for p in arm]
    xs,ys=zip(*(p['xy'] for p in points))
    unresolved={}
    buckets=defaultdict(list)
    for p in points:
        buckets[tuple(floor(v/16) for v in p['xy'])].append(p)
    with ExitStack() as stack:
        db=stack.enter_context(closing(open_index(index)))
        stock=InstalledAssets(root,db,stack)
        for row in local_placements(db,(min(xs)-250,min(ys)-250,max(xs)+250,max(ys)+250)):
            try:
                layers=survey_faces(stock,row)
            except (ValueError,KeyError,TypeError) as exc:
                bounds=tuple(db.execute('SELECT minx,miny,maxx,maxy FROM placement_spatial WHERE id=?',(row['id'],)).fetchone())
                count=sum(bounds[0]<=p['xy'][0]<=bounds[2] and bounds[1]<=p['xy'][1]<=bounds[3] for p in points)
                unresolved[row['id']]=dict(reason=str(exc),bounds=bounds,samples_in_index_bounds=count)
                continue
            heights=defaultdict(lambda: [set(),set()])
            for layer,faces in enumerate(layers):
                for face in faces:
                    xx,yy=zip(*(v[:2] for v in face))
                    for i in range(floor(min(xx)/16),floor(max(xx)/16)+1):
                        for j in range(floor(min(yy)/16),floor(max(yy)/16)+1):
                            for sample in buckets.get((i,j),()):
                                for z in point_heights(*sample['xy'],[face]):
                                    heights[id(sample)][layer].add(round(z,3))
            for sample in points:
                hit=heights.get(id(sample))
                if hit:
                    sample['hits'].append(dict(placement=row['id'],model=row['label'],render=sorted(hit[0]),collision=sorted(hit[1])))
        stock.source.verify()
    dest=analysis/'phase9c_primary_route_surveys'/package.checksum/(node.replace(':','-')+f'-reach-{reach:g}.json')
    dest.parent.mkdir(parents=True,exist_ok=True)
    write(dest,encoded(dict(manifest=package.checksum,node=node,origin=origin,reach=reach,traces=traces,arms=arms,unresolved=unresolved,
        scope='Stock render and collision elevations at transverse samples. Graph elevations are reference only.')))
    print(dest)
    for key,samples in arms.items():
        models=defaultdict(int)
        for sample in samples:
            for hit in sample['hits']:
                models[hit['model']]+=1
        print(key,len(samples),dict(models))
    print('unresolved placements intersecting samples', {k:v for k,v in unresolved.items() if v['samples_in_index_bounds']})


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('node')
    parser.add_argument('--reach',type=float,default=45)
    parser.add_argument('--probe',type=float,default=0)
    args=parser.parse_args()
    survey(Path(__file__).resolve().parents[1],args.node,args.reach,probe=args.probe)
