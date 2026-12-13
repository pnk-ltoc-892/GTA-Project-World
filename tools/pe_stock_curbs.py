"""Construct chamfered sidewalk corners at stock road openings with two measured levels."""
from math import dist
from statistics import median

from pe_terrain_engine import area,cross
from pe_road_construction import RoadCollisionValidator


def curb_geometry(sectors,center):
    heights=[p[k][2] for p in sectors for k in ('a','b')]
    low=min(heights)
    high=max(heights)
    if not .08<high-low<.3:
        raise ValueError('Opening requires a separate grade design')
    mid=(low+high)/2
    base=median([v for v in heights if v<mid])
    if any(min(abs(z-low),abs(z-high))>.02 for z in heights):
        raise ValueError('Curb elevations need a graded profile')
    segments=[(tuple(s['a']),tuple(s['b'])) for s in sectors if dist(s['a'][:2],s['b'][:2])>.005]
    start=next(i for i,(a,b) in enumerate(segments) if max(a[2],b[2])<mid)
    segments=segments[start:]+segments[:start]
    for (_,a),(b,_) in zip(segments,segments[1:]+segments[:1]):
        if dist(a[:2],b[:2])>2/128+1e-7:
            raise ValueError('Opening has a disconnected stock edge')
    # Weld neighboring render sockets without losing the vertical curb step.
    joints=[]
    for i,(a,b) in enumerate(segments):
        prev,end=segments[i-1]
        dx,dy=end[0]-prev[0],end[1]-prev[1]
        ux,uy=b[0]-a[0],b[1]-a[1]
        det=dx*uy-dy*ux
        point=tuple((v+w)/2 for v,w in zip(end[:2],a[:2]))
        if abs(det)>.1*dist(prev[:2],end[:2])*dist(a[:2],b[:2]):
            t=((a[0]-end[0])*uy-(a[1]-end[1])*ux)/det
            candidate=(end[0]+t*dx,end[1]+t*dy)
            if max(dist(candidate,q[:2]) for q in (end,a))<=.025:
                point=candidate
        joints.append(point)
    segments=[((*joints[i],a[2]),(*joints[(i+1)%len(joints)],b[2]))
              for i,(a,b) in enumerate(segments)]
    floor=(*center[:2],base)
    pavement=[]
    sidewalks=[]
    walls=[]
    corners=[]
    for a,b in segments+[segments[0]]:
        if min(a[2],b[2])>mid:
            if not corners:corners.append(a)
            corners.append(b)
            continue
        if corners:
            top_a,top_b=corners[0],corners[-1]
            bottom_a=(*top_a[:2],base)
            bottom_b=(*top_b[:2],base)
            pavement.append((floor,bottom_a,bottom_b))
            if len(corners)==3:
                sidewalks.append(tuple(corners))
            else:
                pivot=tuple(sum(axis)/len(corners) for axis in zip(*corners))
                for first,last in zip(corners,corners[1:]+corners[:1]):
                    sidewalks.append((pivot,first,last))
            walls.extend([(bottom_a,top_a,top_b),(bottom_a,top_b,bottom_b)])
            corners=[]
        pavement.append((floor,(*a[:2],base),(*b[:2],base)))
    pavement.pop()
    horizontal=pavement+sidewalks
    if not sidewalks or any(cross(*f)<=0 for f in horizontal):
        raise ValueError('Invalid raised corner shape')
    RoadCollisionValidator().no_overlaps(horizontal)
    reference=sum(area((floor,a,b)) for a,b in segments)
    if abs(reference-sum(map(area,horizontal)))>.01:
        raise ValueError('Corner surfaces do not partition the opening')
    return pavement,sidewalks,walls

def pack_curbs(opening,center,origin,model_id,name,material,sidewalk,projection):
    from pe_prototype_formats import bounds,col3,dff
    from pe_road_geometry import normal
    from math import hypot
    def local(p):
        return tuple(v-base for v,base in zip(p,origin))
    layers=opening['layers']
    # The street and sidewalks share XY cuts. Vertical faces retain their own normals.
    groups=curb_geometry(layers['collision']['sectors'],center)
    visual=curb_geometry(layers['render']['sectors'],center)
    if list(map(len,visual))!=list(map(len,groups)):
        raise ValueError('Stock render and collision curb topologies differ')
    vertices=[]
    normals=[]
    indices=[]
    materials=[]
    uv=[]
    for kind,faces in enumerate(visual):
        for face in faces:
            offset=len(vertices)
            indices.append((offset,offset+1,offset+2))
            materials.append(int(kind!=0))
            n=normal(*face)
            for p in face:
                vertices.append(local(p))
                normals.append(tuple(v/hypot(*n) for v in n))
                if kind==2:
                    uv.append((dist(p[:2],face[0][:2])/2,p[2]/2))
                elif kind==1:
                    uv.append((p[0]/5,p[1]/5))
                else:
                    uv.append(tuple(dx*p[0]+dy*p[1]+bias for dx,dy,bias in projection))
    textures=[material['texture'],sidewalk]
    render=dff(vertices,indices,uv,textures,name,normals=normals,face_materials=materials)
    support=[local(p) for faces in groups for tri in faces for p in tri]
    collision=col3(support,indices,name,model_id,material['surface'])
    model=dict(name=name,id=model_id,position=origin,bounds=bounds(vertices),surface=material['surface'],
               vertices=len(vertices),faces=len(indices),upper_faces=len(groups[0])+len(groups[1]),
               texture=textures[0],textures=textures,dictionary=material['dictionary'],draw=material['draw_distance'],
               matched_faces=True,collision_bounds=bounds(support))
    return model,render,collision
