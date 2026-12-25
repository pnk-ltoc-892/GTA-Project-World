"""Small, bounded writers for the Phase 6 static mesh subset."""
from io import BytesIO
from math import dist, isfinite
from struct import iter_unpack, pack, unpack_from

from pe_road_geometry import col_triangles, normal, point_heights, render_triangles
from pe_world_formats import child, chunks, geometry as geometry_vertices, geometry_layout, img_directory, name

RW = 0x1803FFFF
SECTOR = 2048
COL_MEMBER = "pe6argal.col"


def chunk(tag, payload=b""):
    return pack("<3I",tag,len(payload),RW)+payload


def cstring(text):
    data = text.encode("ascii")+b"\0"
    return data+b"\0"*(-len(data)%4)


def bounds(vertices):
    axes = list(zip(*vertices))
    return [min(a) for a in axes]+[max(a) for a in axes]


def check_area(triangles, label):
    for i,face in enumerate(triangles):
        vector = normal(*face)
        if not all(map(isfinite,vector)) or not any(vector):
            raise ValueError(f"{label} has a zero-area or invalid face at index {i}")


def check_mesh(vertices,faces,model):
    if not vertices or not faces or len(vertices)>65535 or len(faces)>65535:
        raise ValueError("prototype mesh exceeds static format limits")
    if any(len(p)!=3 or not all(map(isfinite,p)) for p in vertices):
        raise ValueError("invalid mesh coordinates")
    if any(len(set(f))!=3 or min(f)<0 or max(f)>=len(vertices) for f in faces):
        raise ValueError("invalid mesh face indices")
    check_area((tuple(vertices[i] for i in f) for f in faces),model)


def dff(vertices,faces,uv,texture,model,*,normals=None,face_materials=None,colors=None):
    """Write a static mesh. colors is an optional (day, night) pair of per-vertex RGBA rows."""
    check_mesh(vertices,faces,model)
    if len(uv)!=len(vertices) or any(len(p)!=2 or not all(map(isfinite,p)) for p in uv):
        raise ValueError("invalid static mesh UVs")
    textures = (texture,) if isinstance(texture,str) else tuple(texture)
    assignments = [0]*len(faces) if face_materials is None else face_materials
    if (not textures or len(assignments)!=len(faces) or
            any(not 0<=i<len(textures) for i in assignments)):
        raise ValueError("invalid static mesh materials")
    if normals is not None and (len(normals)!=len(vertices) or
            any(len(p)!=3 or not all(map(isfinite,p)) or
                abs(dist(p,(0,0,0))-1)>1e-5 for p in normals)):
        raise ValueError("invalid static mesh normals")
    box = bounds(vertices)
    center = [(a+b)/2 for a,b in zip(box[:3],box[3:])]
    radius = max(dist(center,p) for p in vertices)
    base = pack("<4I",0x1002E|(0x10 if normals is not None else 0),len(faces),len(vertices),1)
    if colors is not None and any(len(rows)!=len(vertices) for rows in colors):
        raise ValueError("invalid static mesh colors")
    base += b"\xff"*4*len(vertices) if colors is None else b"".join(map(bytes,colors[0]))
    base += b"".join(pack("<2f",*p) for p in uv)
    base += b"".join(pack("<4H",b,a,mat,c) for (a,b,c),mat in zip(faces,assignments))
    base += pack("<4f2I",*center,radius,1,int(normals is not None))
    base += b"".join(pack("<3f",*p) for p in vertices)
    if normals is not None:
        base += b"".join(pack("<3f",*p) for p in normals)
    materials = chunk(1,pack("<I",len(textures))+pack("<i",-1)*len(textures))
    binmesh = pack("<3I",0,len(textures),3*len(faces))
    for n,title in enumerate(textures):
        raster = chunk(6,chunk(1,pack("<2B2x",6,0x11))+
                       chunk(2,cstring(title))+chunk(2,cstring(""))+chunk(3))
        info = chunk(1,pack("<I4BII3f",0,255,255,255,255,0,1,1,1,1))
        materials += chunk(7,info+raster+chunk(3))
        indices = [v for face,mat in zip(faces,assignments) if mat==n for v in face]
        binmesh += pack("<2I",len(indices),n)+pack(f"<{len(indices)}I",*indices)
    materials = chunk(8,materials)
    geometry = chunk(15,chunk(1,base)+materials+chunk(3,chunk(0x50e,binmesh)+
        (b"" if colors is None else chunk(0x253f2f9,pack("<I",1)+b"".join(map(bytes,colors[1]))))))
    frame = pack("<I12fiI",1,1,0,0,0,1,0,0,0,1,0,0,0,-1,0)
    frames = chunk(14,chunk(1,frame)+chunk(3,chunk(0x253f2fe,cstring(model))))
    atomic = chunk(20,chunk(1,pack("<4I",0,0,5,0))+chunk(3))
    return chunk(16,chunk(1,pack("<3I",1,0,0))+frames+
                 chunk(26,chunk(1,pack("<I",1))+geometry)+atomic+chunk(3))


def col3(vertices,faces,model,model_id,material):
    check_mesh(vertices,faces,model)
    quantized = [tuple(round(v*128) for v in p) for p in vertices]
    if any(not -32768<=v<=32767 for p in quantized for v in p):
        raise ValueError("COL vertex outside signed compression range")
    check_area((tuple(quantized[i] for i in f) for f in faces),f"{model} quantized COL")
    coords = [tuple(v/128 for v in p) for p in quantized]
    box = bounds(coords)
    center = [(a+b)/2 for a,b in zip(box[:3],box[3:])]
    radius = max(dist(center,p) for p in coords)
    verts = b"".join(pack("<3h",*p) for p in quantized)
    # The installed COL approach decks store the reverse of DFF front-face winding.
    triangles = b"".join(pack("<3H2B",a,c,b,material,0xff) for a,b,c in faces)
    if len(model.encode("ascii"))>=22 or not 0<=material<256:
        raise ValueError("COL model name or material exceeds format limits")
    return (pack("<4sI22sH10f",b"COL3",112+len(verts)+len(triangles),
                 model.encode("ascii"),model_id&0xffff,*box,*center,radius)
            +pack("<HHHBx7I3I",0,0,len(faces),0,2,0,0,0,116,116+len(verts),0,0,0,0)
            +verts+triangles)


def img(entries):
    directory, payload = bytearray(b"VER2"+pack("<I",len(entries))),bytearray()
    sector = (8+32*len(entries)+SECTOR-1)//SECTOR
    for title,data in entries:
        encoded = title.encode("ascii")
        count = (len(data)+SECTOR-1)//SECTOR
        if len(encoded)>=24 or not 0<count<=65535:
            raise ValueError("invalid prototype IMG entry")
        directory.extend(pack("<I2H24s",sector,count,0,encoded))
        payload.extend(data)
        payload.extend(bytes(-len(data)%SECTOR))
        sector += count
    return bytes(directory)+bytes(-len(directory)%SECTOR)+bytes(payload)


def raster_names(payload):
    dictionary = child(payload,0x16)
    if dictionary is None:
        raise ValueError("unsupported TXD dictionary")
    names = set()
    for tag,_,native in chunks(dictionary):
        if tag==0x15:
            data = child(native,1)
            if data is None or len(data)<72 or unpack_from("<I",data)[0] not in (8,9):
                raise ValueError("unsupported TXD native raster layout")
            names.add(name(data[8:40]).casefold())
    return names


def col_materials(payload,offset):
    count, = unpack_from("<H",payload,offset+76)
    faces = offset+4+unpack_from("<I",payload,offset+100)[0]
    return [unpack_from("<3H2B",payload,faces+n*8)[3] for n in range(count)]


def validate_buffers(archive, models, col_member=COL_MEMBER):
    entries = list(img_directory(BytesIO(archive),len(archive)))
    expected = [m["name"]+".dff" for m in models]+[col_member]
    if [r[1] for r in entries]!=expected:
        raise ValueError("archive directory differs from model manifest")
    _,_,start,length = entries.pop()
    collision = archive[start:start+length]
    offset = 0
    stats = []
    for (_,_,start,length),model in zip(entries,models):
        raw = archive[start:start+length]
        faces = render_triangles(raw)
        if len(faces)!=model["upper_faces"]:
            raise ValueError("DFF round-trip changed upward faces")
        clump = child(raw,16)
        _,version,geometry = next(c for c in chunks(child(clump,26)) if c[0]==15)
        textures = [name(child(child(mat,6),2)) for tag,_,mat in chunks(child(geometry,8)) if tag==7]
        if textures!=list(model.get("textures",[model["texture"]])):
            raise ValueError("DFF round-trip changed texture")
        body,flags,face_count,vertex_count,_,start = geometry_layout(geometry,version)
        if face_count!=model["faces"] or vertex_count!=model.get("vertices",vertex_count):
            raise ValueError("DFF round-trip changed full geometry size")
        face_data = list(iter_unpack("<4H",body[start:start+8*face_count]))
        entries_3d, _ = geometry_vertices(geometry,version)
        points = list(entries_3d)
        if len(points)!=vertex_count:
            raise ValueError("DFF round-trip changed render vertices")
        check_area(((points[a],points[b],points[c]) for b,a,_,c in face_data),
                   model["name"]+" decoded DFF")
        paired = model.get("matched_faces",False)
        if paired:
            morph = start+8*face_count
            normals_at = morph+24+12*vertex_count
            if (not flags&0x10 or unpack_from("<I",body,morph+20)[0]!=1 or
                    len(body)!=normals_at+12*vertex_count or
                    any(not all(map(isfinite,n)) or abs(dist(n,(0,0,0))-1)>1e-5
                        for n in iter_unpack("<3f",body[normals_at:])) or
                    any(mat>=len(textures) for _,_,mat,_ in face_data)):
                raise ValueError("DFF round-trip changed normals or material assignments")
        if unpack_from("<H",collision,offset+30)[0] != model["id"]&0xffff:
            raise ValueError("COL model hint does not match IDE")
        parsed = col_triangles(collision,offset,model["name"])
        if len(parsed)!=model.get("collision_faces",model["faces"]):
            raise ValueError("COL round-trip changed face count")
        check_area(parsed,model["name"]+" decoded COL")
        if set(col_materials(collision,offset))!={model["surface"]}:
            raise ValueError("COL round-trip changed surface material")
        if max(abs(a-b) for a,b in zip(bounds([p for t in parsed for p in t]),model.get("collision_bounds",model["bounds"])))>.004:
            raise ValueError("COL compression exceeded half a quantization unit")
        residual = 0.
        if paired:
            model_support = [f for f in parsed if
                             (f[1][0]-f[0][0])*(f[2][1]-f[0][1])-
                             (f[1][1]-f[0][1])*(f[2][0]-f[0][0]) < -1e-9]
            if len(model_support)!=len(faces):
                raise ValueError("DFF and COL differ in the number of support faces")
            pairs = ((face,(support,)) for face,support in zip(faces,model_support))
        else:
            pairs = ((face,parsed) for face in faces)
        for face,support in pairs:
            x,y,z = (sum(v)/3 for v in zip(*face))
            nearest = min((abs(height-z) for height in point_heights(x,y,support)),default=float("inf"))
            residual = max(residual,nearest)
        if residual>.025:
            raise ValueError("exported COL support deviates from render crest")
        offset += 8+unpack_from("<I",collision,offset+4)[0]
        stats.append({"model":model["name"],"render_upward":len(faces),"collision":len(parsed),
                      "max_contact_delta":residual})
    if not 0<=len(collision)-offset<SECTOR or any(collision[offset:]):
        raise ValueError("unexpected data after streamed COL records")
    return stats
