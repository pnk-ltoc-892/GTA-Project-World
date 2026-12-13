"""Resume per-junction geometry checks for the full network screening queue."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from pe_landmass_atlas import write
from pe_stock_junction_survey import survey
from pe_stock_junction_contacts import measure
from pe_stock_road_opening import run
from pe_stock_road_clearance import audit
from pe_stock_junction_fit import fit
from pe_world_build import load,encoded,file_hash


def batch(root):
    a=root/'analysis'
    ptr=a/'active_construction_receipt.json'
    parent=load(ptr)['manifest_sha256']
    folder=a/'phase9c_primary_route_surveys'/parent
    candidates=load(folder/'junction_surface_audit.json')
    queue=load(folder/'junction_queue.json')
    if parent!=candidates['manifest'] or parent!=queue['manifest']:
        raise ValueError('Network inventory needs refresh')
    jobs={v['node']:v for v in queue['bounded']+queue.get('forks',[])}
    output=folder/'qualification.json'
    records=load(output)['records'] if output.exists() else {}
    for r in sorted(candidates['results'],key=lambda r:-(r['minimum'] or 0)):
        if not r['bounded'] or r['minimum']<=1:continue
        node=r['node']
        if load(ptr)['manifest_sha256']!=parent:raise ValueError('Active installation changed')
        if records.get(node,{}).get('status')=='fitted':continue
        if any(abs(h-r['level'])<.5 for hit in r['center_hits'] for h in hit['collision']):
            records[node]=dict(status='retain existing collision',evidence=r['center_hits'])
            continue
        row=jobs[node]
        reach=round(max(30,row['longest']+10),2)
        path=folder/(node.replace(':','-')+f'-reach-{reach:g}.json')
        stage='survey'
        try:
            with redirect_stdout(StringIO()):
                if row.get('branches'):
                    survey(root,node,reach,probe=8)
                    traces=load(path)['traces']
                    if not all(traces[n].get('branches') for n in row['branches']):
                        raise ValueError('Missing branch evidence')
                elif not path.exists():
                    survey(root,node,reach)
                stage='contacts'
                ids=sorted({v['contact']['placement'] for v in row['arms']})
                measure(root,path,ids)
                contact=load(path.with_name(path.stem+'-contacts.json'))
                if not all(v for arm in contact['contacts'].values() for v in arm.values()):
                    raise ValueError('Partial pavement width or interrupted approach')
                stage='opening'
                run(path)
                stage='clearance'
                audit(path)
                stage='fit'
                fit(path)
            report=folder/(node.replace(':','-')+'-fit')/'fit.json'
            records[node]=dict(status='fitted',survey=path.name,fit=file_hash(report))
        except (ValueError,KeyError,IndexError,TypeError) as exc:
            records[node]=dict(status='needs review',stage=stage,survey=path.name,reason=str(exc))
        write(output,encoded(dict(manifest=parent,records=records)))
        print(node,records[node],flush=True)


    write(output,encoded(dict(manifest=parent,records=records)))


if __name__=='__main__':
    batch(Path(__file__).resolve().parents[1])
