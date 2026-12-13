"""Find all unsupported graph junctions bounded by stock contacts on every approach."""
from collections import defaultdict
from math import dist
from pathlib import Path

from pe_landmass_atlas import write
from pe_road_approach import active_package
from pe_world_build import digest,encoded,file_hash,load


def inventory(root):
    analysis=root/'analysis'
    base=analysis/'phase9c_construction_batch'
    pointer=load(analysis/'active_construction_receipt.json')
    ledger=load(analysis/'construction_backlog.json')
    package=active_package(root,base,pointer['manifest_sha256'])
    coverage=package.manifest['coverage']
    source=analysis/'phase9c_primary_route_surveys'
    prior=load(source/'primary_road_survey.json')
    graph=base/load(base/'plan.json')['graph']['path']
    if (file_hash(graph)!=prior['graph'] or prior['index']!=ledger['index_sha256']
            or ledger['active_installation_receipt']!=pointer['receipt']):
        raise ValueError('Stale network contact survey')
    contacts={}
    data=load(graph)
    positions={n['id']:n['xyz'] for n in data['nodes']}
    neighbors=defaultdict(set)
    for edge in data['edges']:
        a,b=edge['from'],edge['to']
        neighbors[a].add(b)
        neighbors[b].add(a)
    tiles=defaultdict(list)
    for key in neighbors:
        tiles[key.split(':')[1]].append(key)
    checkpoints=source/prior['stock_checkpoints']
    for tile,nodes in tiles.items():
        record=load(checkpoints/(tile+'.json'))
        if record['digest']!=digest(encoded([checkpoints.name,sorted(nodes),record['hits']])):
            raise ValueError('Changed network checkpoint '+tile)
        contacts.update(record['hits'])
    installed=set(coverage.get('stock_junctions',{}))
    installed.update(n for pair in coverage['built_graph_pairs'] for n in pair)
    ranked=[]
    unresolved=[]
    forks=[]
    for node,arms in sorted(neighbors.items()):
        if len(arms)<3 or node in contacts or node in installed: continue
        ends=[]
        for arm in sorted(arms):
            prev,current=node,arm
            seen={node}
            length=dist(positions[node][:2],positions[arm][:2])
            while current not in contacts and current not in seen and len(neighbors[current])==2:
                seen.add(current)
                nxt=next(k for k in neighbors[current] if k!=prev)
                length+=dist(positions[current][:2],positions[nxt][:2])
                prev,current=current,nxt
            if current in contacts:
                ends.append(dict(arm=arm,length=length,contact=contacts[current]))
        if len(arms)!=len(ends):
            unresolved.append(dict(node=node,degree=len(arms),anchored=len(ends)))
            # A divided road may branch inside the pavement opening. These
            # remain unresolved until all outgoing lanes have physical traces.
            short=arms-{e['arm'] for e in ends}
            if (len(ends)>=2 and all(len(neighbors[k])>=3 and
                    dist(positions[node][:2],positions[k][:2])<=12 for k in short)):
                forks.append(dict(node=node,origin=positions[node],arms=ends,
                                  branches=sorted(short),longest=max(e['length'] for e in ends)))
            continue
        levels=[r['contact']['collision_z'] for r in ends]
        ranked.append(dict(node=node,origin=positions[node],arms=ends,relief=max(levels)-min(levels),
                           longest=max(r['length'] for r in ends)))
    ranked.sort(key=lambda r:(r['relief']>.25,r['longest'],r['node']))
    output=source/package.checksum
    output.mkdir(exist_ok=True)
    write(output/'junction_queue.json',encoded(dict(manifest=package.checksum,bounded=ranked,forks=forks,
        unresolved=unresolved,scope='Survey leads only. Resolve stock pavement, ground and local exclusions before construction.')))
    print(len(ranked),len(unresolved),'including',len(forks),'short fork candidates')
    for r in ranked[:10]:print(r['node'],round(r['longest'],2),[a['contact']['model'] for a in r['arms']])


if __name__=='__main__':
    inventory(Path(__file__).resolve().parents[1])
