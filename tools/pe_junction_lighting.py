"""Transfer measured day/night road colors onto generated static crossings."""
from math import dist
from struct import iter_unpack

import pe_world_formats as fmt
from pe_asset_registry import locator
from pe_prototype_formats import chunk,RW
from pe_urban_field import local_placements
from pe_world_build import digest


NIGHT=0x253f2f9


def colors(geo,version):
    data,flags,_,count,_,_=fmt.geometry_layout(geo,version)
    if not flags&8 or flags&0x01000000:
        raise ValueError('Expected a prelit static road')
    pos=28 if fmt.rw_version(version)<0x34000 else 16
    extra=fmt.child(fmt.child(geo,3),NIGHT)
    if extra is None or len(extra)!=4+4*count or bytes(extra[:4])!=bytes([255])*4:
        raise ValueError('Unqualified night color layout')
    return list(zip(iter_unpack('<4B',data[pos:pos+count*4]),iter_unpack('<4B',extra[4:]),strict=True))


def nearby_colors(world,report):
    stock=world.stock
    x,y,z=report['model']['position']
    ident=report['donor']['placement']
    row=next((r for r in local_placements(world._world,(x-50,y-50,x+50,y+50)) if r['id']==ident),None)
    if not row:
        raise ValueError('Missing stock road donor')
    asset=stock.rows[row['dff_id']]
    raw=stock.read(locator(asset,'dff'))
    rot=fmt.instance_rotation(tuple(row[k] for k in ('qx','qy','qz','qw')),row['flags'])
    origin=[row[k] for k in 'xyz']
    samples=[]
    for frames,geos,atomics,_ in fmt.dff_clumps(raw):
        for frame,mesh in atomics:
            version,geo=geos[mesh]
            for p,pair in zip(fmt.geometry(geo,version)[0],colors(geo,version),strict=True):
                q=fmt.transform(fmt.frame_point(frames,frame if frames else -1,p),origin,rot)
                if abs(q[2]-z)<.06 and dist(q[:2],(x,y))<24:
                    samples.append((q,pair))
    if not samples:
        raise ValueError('No level road samples')
    return samples,dict(placement=ident,sha256=digest(raw),samples=len(samples))


def relight(raw,position,samples):
    """Rebuild only color chunks in a single generated DFF, preserving UVs and normals."""
    geo=fmt.child(fmt.child(fmt.child(raw,16),26),15)
    data,flags,_,count,_,_=fmt.geometry_layout(geo,RW)
    if flags!=0x1003e or fmt.child(fmt.child(geo,3),NIGHT) is not None:
        raise ValueError('Expected an unmodified generated crossing')
    output=[]
    for point in fmt.geometry(geo,RW)[0]:
        p=tuple(a+b for a,b in zip(point,position))
        nearest=sorted((dist(p,q),pair) for q,pair in samples)[:4]
        if not nearest or nearest[0][0]>12:
            raise ValueError('Missing nearby lighting evidence')
        weights=[1/max(.001,d)**2 for d,_ in nearest]
        output.append(tuple(tuple(round(sum(w*pair[k][c] for w,(_,pair) in zip(weights,nearest))/sum(weights))
                                  for c in range(4)) for k in range(2)))
    if len(output)!=count:
        raise ValueError('Lighting count mismatch')
    def replace(body,tag,update):
        entries=list(fmt.chunks(body))
        if sum(t==tag for t,_,_ in entries)!=1 or any(v!=RW for _,v,_ in entries):
            raise ValueError('Unexpected generated clump structure')
        return b''.join(chunk(t,update(bytes(p)) if t==tag else bytes(p)) for t,_,p in entries)
    day=b''.join(bytes(a) for a,_ in output)
    night=b''.join(bytes(b) for _,b in output)
    revised=replace(geo,1,lambda b:b[:16]+day+b[16+len(day):])
    revised=replace(revised,3,lambda b:b+chunk(NIGHT,bytes([255])*4+night))
    result=replace(raw,16,lambda c:replace(c,26,lambda g:replace(g,15,lambda _:revised)))
    if colors(fmt.child(fmt.child(fmt.child(result,16),26),15),RW)!=output:
        raise ValueError('Lighting failed round trip')
    return result,dict(day=digest(day),night=digest(night),vertices=count)
