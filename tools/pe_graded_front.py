"""Continue an installed terrain edge north to surveyed stock infrastructure."""
from math import ceil,dist,floor,hypot
from pe_terrain_engine import area,cross,height_at,triangle_overlap
from pe_urban_field import local_placements,survey_faces,walk_report
from pe_world_build_geometry import Spatial,extent


def at(edge,x):
    a,b=edge
    return tuple(m+(n-m)*(x-a[0])/(b[0]-a[0]) for m,n in zip(a,b))


def envelope(faces,left,right,bottom,top,*,retain_steps=False):
    """Recover the first edge at each X, including crossings inside spans."""
    edges=set()
    for f in faces:
        for p,q in zip(f,(*f[1:],f[0])):
            a,b=sorted((tuple(p),tuple(q)))
            if b[0]-a[0]<1e-7 or b[0]<=left or a[0]>=right:continue
            if min(a[1],b[1])>top or max(a[1],b[1])<bottom:continue
            edges.add((a,b))
    cuts=sorted({left,right,*(p[0] for e in edges for p in e if left<p[0]<right)})
    spans=[]
    for lo,hi in zip(cuts,cuts[1:]):
        if hi-lo<1e-8:continue
        active=[e for e in edges if e[0][0]<=lo and e[1][0]>=hi]
        while active:
            def key(e):
                p,q=at(e,lo),at(e,hi)
                return round(p[1],8),q[1],p[2],e
            e=min(active,key=key)
            end=hi
            for other in active:
                d=at(other,lo)[1]-at(e,lo)[1]
                h=at(e,hi)[1]-at(other,hi)[1]
                if d>1e-8 and h>1e-8:end=min(end,lo+(hi-lo)*d/(d+h))
            if spans and spans[-1][2]==e and abs(spans[-1][1]-lo)<1e-7:
                spans[-1]=(spans[-1][0],end,e)
            else:spans.append((lo,end,e))
            if end==hi:break
            active.remove(e)
            lo=end
    if not spans or spans[0][0]!=left or spans[-1][1]!=right:
        raise ValueError('Street does not span the selected front')
    # At two independently compressed road ends a short side wall can be
    # exposed between the curbs. Bridge only a sub-grid separation.
    spans=[s for i,s in enumerate(spans) if not (0<i<len(spans)-1 and s[1]-s[0]<1/128
           and dist(at(spans[i-1][2],s[0]),at(spans[i+1][2],s[1]))<=1/128)]
    chain=[at(spans[0][2],left)]
    for (start,x,e),(y,end,other) in zip(spans,spans[1:]):
        p,q=at(e,x),at(other,y)
        if dist(p,q)>.016:raise ValueError(f'Broken stock boundary {p} to {q}')
        if retain_steps and p[1]-q[1]>.001 and x-start>.02:chain.append(at(e,x-1/128))
        chain.append(min(p,q,key=lambda v:v[1]))
        if retain_steps and q[1]-p[1]>.001 and end-y>.02:chain.append(at(other,y+1/128))
    chain.append(at(spans[-1][2],right))
    if any(not bottom<p[1]<=top for p in chain):raise ValueError('Street outside survey')
    return chain


def strip(north,south,collision):
    """Match surveyed bends. Snap inward and bound residuals at every line break."""
    x0=north[0][0]
    y0=max(a[1] for a in south)
    if abs(south[1][1]-south[0][1])>.001:raise ValueError('Expected a horizontal front')
    def point(x):
        for a,b in zip(north,north[1:]):
            if a[0]-1e-8<=x<=b[0]+1e-8:return at((a,b),x)
        raise ValueError('Station outside road')
    stations=[x0]
    for p in north[1:]:
        x=x0+round((p[0]-x0)*128)/128 if collision else p[0]
        if x-stations[-1]<.05:continue
        n=ceil((x-stations[-1])/10)
        start=stations[-1]
        for j in range(1,n+1):
            t=(x-start)*j/n
            stations.append(start+(round(t*128)/128 if collision else t))
    if abs(stations[-1]-north[-1][0])>1e-6:raise ValueError('End outside grid')
    best=None
    for phase in range(64 if collision else 1):
        base=y0+(phase/8192 if collision else .00002)
        rail=[]
        for x in stations:
            _,y,z=point(x)
            y=base+floor((y-base)*128+1e-8)/128 if collision else y-.00002
            rail.append((x,y,z))
        gaps=[base-y0]+[point(x)[1]-y for x,y,_ in rail]
        for a,b in zip(rail,rail[1:]):
            gaps.extend(p[1]-at((a,b),p[0])[1] for p in north if a[0]<p[0]<b[0])
        if min(gaps)<-1e-8:continue
        candidate=(max(gaps),sum(gaps),base,rail)
        if best is None or candidate<best:best=candidate
    if not best or best[0]>.008:raise ValueError(f'No continuous inward grid fit {best and best[0]}')
    gap,_,base,rail=best
    cols=[]
    for p in rail:
        foot=(p[0],base,at(south,p[0])[2])
        cols.append([tuple(a+(b-a)*j/4 for a,b in zip(foot,p)) for j in range(5)])
    faces=[]
    for l,r in zip(cols,cols[1:]):
        for a,b,c,d in zip(l,r,r[1:],l[1:]):
            faces.extend(((a,b,c),(a,c,d)))
    return dict(faces=faces,area=sum(map(area,faces)),max_gap=gap,north=north,
                front=[cols[0],cols[-1]],contacts=[(l[i],r[i]) for i in (0,-1) for l,r in zip(cols,cols[1:])])


def survey(world,ids,parent,window,overlay):
    left,right,top=window
    if not 12<=right-left<=180 or abs((right-left)*128-round((right-left)*128))>1e-6:
        raise ValueError('Use a span on the COL grid')
    south=[]
    for ring in parent['stock_rings']:
        edges=[(s['b'],s['a']) for s in ring['sectors'] if s.get('front') and s['b'][0]<=left<right<=s['a'][0]]
        if len(edges)!=1:raise ValueError('Missing installed edge')
        south.append(edges[0])
    bottom=min(e[0][1] for e in south)
    if not 5<top-bottom<180:raise ValueError('Invalid street search distance')
    rows=local_placements(world._world,(left-.5,bottom-.5,right+.5,top+.5))
    meshes={r['id']:survey_faces(world.stock,r,include_undersides=True) for r in rows}
    rings=[];layers=[];installed=[]
    for i,key in enumerate(('render','collision')):
        def near(f):
            x,y,u,v=extent(f)
            return u>=left-.5 and x<=right+.5 and v>=bottom-.5 and y<=top+.5
        fs=[f for k in ids for f in meshes[k][i] if near(f)]
        rail=envelope(fs,left,right,bottom+.5,top)
        rings.append(strip(rail,south[i],i))
        layers.append([f for pair in meshes.values() for f in pair[i] if near(f)])
        installed.append(Spatial((f for role in overlay.values() for f in role[key] if near(f)),lambda f:f,size=32))
    center=(left+round((right-left)*64)/128,rings[1]['faces'][0][0][1]+round((top-bottom)*64)/128,
            parent['model']['position'][2])
    return layers,rings,center,installed


def stitch(lower,upper):
    """Join two increasing X chains without changing either contact edge."""
    faces=[]
    i=j=0
    while i+1<len(lower) or j+1<len(upper):
        if j+1==len(upper) or (i+1<len(lower) and lower[i+1][0]<=upper[j+1][0]):
            faces.append((lower[i],lower[i+1],upper[j]))
            i+=1
        else:
            faces.append((lower[i],upper[j+1],upper[j]))
            j+=1
    if any(cross(*f)<=0 for f in faces):raise ValueError('Invalid opposing terrain edges')
    return faces


def inward(points,side,origin):
    """Fit the breakpoints on the compressed grid, allowing no outward cuts."""
    if not origin:return [(x,y-side*.00002,z) for x,y,z in points]
    ox,oy=origin[:2]
    options=[]
    def value(x):
        return next(at((a,b),x)[1] for a,b in zip(points,points[1:]) if a[0]-1e-8<=x<=b[0]+1e-8)
    for x,y,z in points:
        group=[]
        for tick in sorted({floor((x-ox)*128),ceil((x-ox)*128)}):
            sx=ox+tick/128
            if not points[0][0]-1e-8<=sx<=points[-1][0]+1e-8:continue
            sy=oy+side*floor((value(sx)-oy)*128*side+1e-8)/128
            group.append((sx,sy,next(at((a,b),sx)[2] for a,b in zip(points,points[1:])
                                      if a[0]-1e-8<=sx<=b[0]+1e-8)))
        if not group:raise ValueError('Narrow edge outside grid')
        options.append(group)
    states=[(0,[])];limit=.008
    for group in options:
        updates=[]
        for q in group:
            choices=[]
            for cost,path in states:
                gap=(value(q[0])-q[1])*side
                if gap>limit:continue
                if path:
                    p=path[-1]
                    if q[0]<=p[0]:continue
                    gaps=[side*(y-at((p,q),x)[1]) for x,y,_ in points if p[0]<x<q[0]]
                    # For a steep edge in plan view, measure perpendicular width.
                    # The projection is on the segment only when its parameter
                    # lies in [0,1]. Otherwise measure to the nearest endpoint.
                    if any(d< -1e-8 for d in gaps):continue
                    dx,dy=q[0]-p[0],q[1]-p[1]
                    def width(x,y):
                        t=max(0,min(1,((x-p[0])*dx+(y-p[1])*dy)/(dx*dx+dy*dy)))
                        return hypot(x-p[0]-t*dx,y-p[1]-t*dy)
                    if any(width(x,y)>limit for x,y,_ in points if p[0]<x<q[0]):continue
                choices.append((cost+gap,path+[q]))
            if choices:updates.append(min(choices))
        if not updates:raise ValueError(f'No inward grid at {group[0]}')
        states=updates
    return min(states)[1]


def shoulder_bank(south,north,origin):
    lo=inward(south,-1,origin)
    hi=inward(north,1,origin)
    toe=[(x,y+1.5,z) for x,y,z in lo]
    crest=[(x,y-1.5,z) for x,y,z in hi]
    faces=stitch(lo,toe)+stitch(toe,crest)+stitch(crest,hi)
    return dict(faces=faces,area=sum(map(area,faces)),north=north,south=south,
                fitted=[lo,hi],
                front=[[row[i] for row in (lo,toe,crest,hi)] for i in (0,-1)],
                contacts=[(a,b) for row in (lo,hi) for a,b in zip(row,row[1:])])


def rail_distance(a,b):
    def width(p):
        def distance(q,r):
            dx,dy=r[0]-q[0],r[1]-q[1]
            x,y=p[0]-q[0],p[1]-q[1]
            t=max(0,min(1,(x*dx+y*dy)/(dx*dx+dy*dy)))
            return hypot(x-dx*t,y-dy*t)
        return min(distance(q,r) for q,r in zip(b,b[1:]))
    return max(map(width,a))


def paired_grade(visual,collision):
    """Require actual steep material faces with corresponding collision."""
    def slope(f):
        x,y,z=f[0]
        return hypot(height_at((x+1,y),f)-z,height_at((x,y+1),f)-z)
    measured=[]
    for f,_,texture in visual:
        if area(f)<1 or slope(f)<=.5:continue
        for q in collision:
            if area(q)<1:continue
            common=triangle_overlap(f,q)
            if area(common)<.95*area(f):continue
            if max(abs(height_at(p,f)-height_at(p,q)) for p in common)>.025:continue
            measured.append(dict(texture=texture,render=f,collision=q,grade=min(slope(f),slope(q))))
    if not measured:raise ValueError('No paired stock slope for selected material')
    return max(measured,key=lambda m:m['grade'])


def between(world,ids,window,overlay,reference):
    left,right,bottom,middle,top=window
    if not 12<right-left<180 or not bottom<middle<top or top-bottom>=180:
        raise ValueError('Invalid opposing edge window')
    rows=local_placements(world._world,(left-.1,bottom,right+.1,top))
    meshes={r['id']:survey_faces(world.stock,r,include_undersides=True) for r in rows}
    if not set(ids)<=meshes.keys():raise ValueError('Missing stock perimeter')
    def near(f):
        x,y,u,v=extent(f)
        return u>=left-.1 and x<=right+.1 and v>=bottom and y<=top
    rings=[];layers=[];installed=[]
    for i,key in enumerate(('render','collision')):
        fs=[f for k in ids for f in meshes[k][i] if near(f)]
        def edge(side):
            # Include crossing faces on the basis of the clipped X interval.
            selected=[]
            for f in fs:
                ys=[p[1] for p in f if left<=p[0]<=right]
                for p,q in zip(f,(*f[1:],f[0])):
                    ys.extend(at((p,q),x)[1] for x in (left,right) if min(p[0],q[0])<x<max(p[0],q[0]))
                if not ys:continue
                if min(ys)<=middle<=max(ys):raise ValueError('Occupied survey axis')
                if side*(ys[0]-middle)>0:selected.append([(x,side*y,z) for x,y,z in f])
            return [(x,side*y,z) for x,y,z in envelope(selected,left,right,side*middle,
                                                        top if side>0 else -bottom,retain_steps=True)]
        south,north=edge(-1),edge(1)
        if i:
            # Try grid origins derived from both measured rail and apron bends.
            candidates=[p for p in south+north if left<p[0]<right]
            phases=set()
            best=None
            for x,_,_ in candidates:
                shift=x+round((left-x)*128)/128-left
                for y in [p[1] for p in candidates]+[middle+k/8192 for k in range(64)]:
                    origin=(left+shift,y)
                    phase=tuple(round((v*128)%1,6)%1 for v in origin)
                    if phase in phases:continue
                    phases.add(phase)
                    try:
                        candidate=shoulder_bank(south,north,origin)
                    except ValueError:continue
                    score=max(max(rail_distance(edge,line),rail_distance(line,edge))
                              for key,line in zip(('south','north'),candidate['fitted'])
                              for edge in (rings[0][key],candidate[key]))
                    if not best or score<best[0]:best=score,origin,candidate
            if not best:raise ValueError('No common grid for opposing edges')
            score,origin,candidate=best
            if score>.008:raise ValueError(f'Unmatched grid bends {score}')
            candidate['max_breakpoint_distance']=score
            rings.append(candidate)
        else:rings.append(shoulder_bank(south,north,None))
        layers.append([f for pair in meshes.values() for f in pair[i] if near(f)])
        installed.append(Spatial((f for role in overlay.values() for f in role[key] if near(f)),lambda f:f,size=32))
    center=(origin[0]+round((right-left)*64)/128,origin[1]+round((middle-origin[1])*128)/128,
            reference['model']['position'][2])
    return layers,rings,center,installed


def validate(decoded,layers,installed,contacts,*,slope_limit=.5,normal=False):
    combined=[]
    slopes=[]
    for winding,fs,existing,prior in zip((1,-1),decoded,layers,installed):
        for f in fs:
            if winding*cross(*f)<=0:raise ValueError('Folded terrain strip')
            x,y,z=f[0]
            slopes.append(hypot(height_at((x+1,y),f)-z,height_at((x,y+1),f)-z))
            for q in existing:
                if area(triangle_overlap(f,q))>1e-7:raise ValueError('Strip intersects stock projection')
        combined.append(fs+existing+prior.values)
    if max(slopes)>slope_limit:raise ValueError(f'Bank exceeds permitted grade {max(slopes)}')
    traces=[]
    for a,b in contacts:
        n=ceil(dist(a,b))
        for j in range(n):
            x,y,z=at((a,b),a[0]+(b[0]-a[0])*(j+.5)/n)
            dx,dy=(a[1]-b[1],b[0]-a[0]) if normal else (0,1)
            scale=.1/hypot(dx,dy)
            traces.append(walk_report((x-dx*scale,y-dy*scale),(x+dx*scale,y+dy*scale),
                                      combined,max_gap=.008,max_curb=.025))
    residual=max(abs(height_at(p,f)-height_at(p,g)) for f in decoded[0] for g in decoded[1]
                 for p in triangle_overlap(f,g))
    if residual>.06:raise ValueError(f'Bank render to collision mismatch {residual}')
    return traces,max(slopes),residual
