"""Small, bounded writers for the Phase 6 static mesh subset."""
from io import BytesIO
from math import dist, isfinite
from struct import pack, unpack_from

from pe_road_geometry import col_triangles, point_heights, render_triangles
from pe_world_formats import child, chunks, img_directory, name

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


def check_mesh(vertices,faces):
    if not vertices or not faces or len(vertices)>65535 or len(faces)>65535:
        raise ValueError("prototype mesh exceeds static format limits")
    if any(len(p)!=3 or not all(map(isfinite,p)) for p in vertices):
        raise ValueError("invalid mesh coordinates")
    if any(len(set(f))!=3 or min(f)<0 or max(f)>=len(vertices) for f in faces):
        raise ValueError("invalid mesh face indices")


def dff(vertices,faces,uv,texture,model):
    check_mesh(vertices,faces)
    if len(uv)!=len(vertices) or any(len(p)!=2 or not all(map(isfinite,p)) for p in uv):
        raise ValueError("invalid static mesh UVs")
    box = bounds(vertices)
    center = [(a+b)/2 for a,b in zip(box[:3],box[3:])]
    radius = max(dist(center,p) for p in vertices)
    base = pack("<4I",0x1002E,len(faces),len(vertices),1)
    base += b"\xff"*4*len(vertices)
    base += b"".join(pack("<2f",*p) for p in uv)
    base += b"".join(pack("<4H",b,a,0,c) for a,b,c in faces)
    base += pack("<4f2I",*center,radius,1,0)
    base += b"".join(pack("<3f",*p) for p in vertices)
    raster = chunk(6,chunk(1,pack("<2B2x",6,0x11))+
                   chunk(2,cstring(texture))+chunk(2,cstring(""))+chunk(3))
    material = chunk(7,chunk(1,pack("<I4BII3f",0,255,255,255,255,0,1,1,1,1))+raster+chunk(3))
    materials = chunk(8,chunk(1,pack("<Ii",1,-1))+material)
    indices = [v for face in faces for v in face]
    binmesh = pack("<5I",0,1,len(indices),len(indices),0)+pack(f"<{len(indices)}I",*indices)
    geometry = chunk(15,chunk(1,base)+materials+chunk(3,chunk(0x50e,binmesh)))
    frame = pack("<I12fiI",1,1,0,0,0,1,0,0,0,1,0,0,0,-1,0)
    frames = chunk(14,chunk(1,frame)+chunk(3,chunk(0x253f2fe,cstring(model))))
    atomic = chunk(20,chunk(1,pack("<4I",0,0,5,0))+chunk(3))
    return chunk(16,chunk(1,pack("<3I",1,0,0))+frames+
                 chunk(26,chunk(1,pack("<I",1))+geometry)+atomic+chunk(3))


def col3(vertices,faces,model,model_id,material):
    check_mesh(vertices,faces)
    quantized = [tuple(round(v*128) for v in p) for p in vertices]
    if any(not -32768<=v<=32767 for p in quantized for v in p):
        raise ValueError("COL vertex outside signed compression range")
    if any(len({quantized[i] for i in f})!=3 for f in faces):
        raise ValueError("COL quantization collapsed a face")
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


def validate_buffers(archive, models):
    entries = list(img_directory(BytesIO(archive),len(archive)))
    expected = [m["name"]+".dff" for m in models]+[COL_MEMBER]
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
        geometry = child(child(clump,26),15)
        material = child(child(geometry,8),7)
        raster = child(material,6)
        if name(child(raster,2))!=model["texture"]:
            raise ValueError("DFF round-trip changed texture")
        if unpack_from("<H",collision,offset+30)[0] != model["id"]&0xffff:
            raise ValueError("COL model hint does not match IDE")
        parsed = col_triangles(collision,offset,model["name"])
        if len(parsed)!=model["faces"]:
            raise ValueError("COL round-trip changed face count")
        if set(col_materials(collision,offset))!={model["surface"]}:
            raise ValueError("COL round-trip changed surface material")
        if max(abs(a-b) for a,b in zip(bounds([p for t in parsed for p in t]),model["bounds"]))>.004:
            raise ValueError("COL compression exceeded half a quantization unit")
        residual = 0.
        for face in faces:
            x,y,z = (sum(v)/3 for v in zip(*face))
            nearest = min((abs(height-z) for height in point_heights(x,y,parsed)),default=float("inf"))
            residual = max(residual,nearest)
        if residual>.025:
            raise ValueError("exported COL support deviates from render crest")
        offset += 8+unpack_from("<I",collision,offset+4)[0]
        stats.append({"model":model["name"],"render_upward":len(faces),"collision":len(parsed),
                      "max_contact_delta":residual})
    if not 0<=len(collision)-offset<SECTOR or any(collision[offset:]):
        raise ValueError("unexpected data after streamed COL records")
    return stats
