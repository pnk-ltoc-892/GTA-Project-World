"""Derive a survey atlas from the installed radar, water and terrain evidence."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack, closing
from hashlib import file_digest
import json
from math import ceil, floor
from pathlib import Path
import struct
from tempfile import NamedTemporaryFile

from pe_road_geometry import inside, point_heights
from pe_urban import InstalledAssets
from pe_urban_field import local_placements, survey_faces
from pe_world_build import encoded, stage_directory
from pe_world_index import open_index
from pe_world_radar import sample


FRAME = 24000
TILES = 96
WATER_COLOR = (115, 133, 172)


def inferred_water(rgb):
    # The calibrated frame perimeter has this palette, including DXT1 variants.
    return max(abs(a-b) for a,b in zip(rgb,WATER_COLOR)) <= 5


class SurveyGrid:
    def __init__(self, samples):
        self.width = TILES*samples
        self.step = 2*FRAME/self.width
        self.locations = [-FRAME+(i+.5)*self.step for i in range(self.width)]

    def indices(self, lower, upper):
        a = (lower+FRAME)/self.step-.5
        b = (upper+FRAME)/self.step-.5
        return range(max(0,ceil(a-1e-8)),min(self.width,floor(b+1e-8)+1))

    def points(self, envelope):
        a,b,c,d = envelope
        for j in self.indices(b,d):
            for i in self.indices(a,c):
                yield j*self.width+i,self.locations[i],self.locations[j]

    def cell(self, ident):
        j,i = divmod(ident,self.width)
        x,y = -FRAME+i*self.step,-FRAME+j*self.step
        return [x,y,x+self.step,y+self.step]


def bounds(poly):
    x,y = zip(*(p[:2] for p in poly))
    return min(x),min(y),max(x),max(y)


def terrain_samples(grid, triangles, candidates):
    result = defaultdict(list)
    for face in triangles:
        for ident,x,y in grid.points(bounds(face)):
            if candidates[ident]:
                result[ident].extend(point_heights(x,y,(face,)))
    return {k:sorted(v) for k,v in result.items() if v}


def close_pair(a,b,tolerance):
    j = 0
    for x in a:
        while j<len(b) and b[j]<x-tolerance:
            j += 1
        if j<len(b) and abs(b[j]-x)<=tolerance:
            return True
    return False


def mask_runs(grid, mask):
    """Represent each contiguous east–west run as a disjoint rectangle."""
    for j in range(grid.width):
        start = None
        end = j*grid.width+grid.width
        for i in range(j*grid.width,end+1):
            if i<end and mask[i]:
                if start is None:
                    start = i
            elif start is not None:
                west,south,_,north = grid.cell(start)
                east = grid.cell(i-1)[2]
                yield [[west,south],[east,south],[east,north],[west,north],[west,south]]
                start = None


def write(path,data):
    with NamedTemporaryFile(dir=path.parent,delete=False) as output:
        temp = Path(output.name)
        output.write(data)
    temp.replace(path)


def run(workspace, output, samples):
    grid = SurveyGrid(samples)
    count = grid.width**2
    land,wet,matched,uncertain = (bytearray(count) for _ in range(4))
    imagery = bytearray(count*3)
    index = workspace/"analysis/project_eagle_world.sqlite"
    with index.open("rb") as handle:
        index_hash = file_digest(handle,"sha256").hexdigest()
    errors,stats = [],Counter()
    with ExitStack() as stack:
        db = stack.enter_context(closing(open_index(index)))
        raster_coords = [(2*i+1)*128//samples for i in range(samples)]
        tile_count = 0
        for tile,payload in db.execute("SELECT tile,payload FROM radar_tile JOIN radar_raster USING(digest) ORDER BY tile"):
            row,col = divmod(tile,TILES)
            if row>=TILES:
                raise ValueError("Indexed radar tile lies outside the calibrated frame")
            tile_count += 1
            for j,v in enumerate(raster_coords):
                start = (grid.width-1-row*samples-j)*grid.width+col*samples
                for i,u in enumerate(raster_coords,start):
                    rgb = sample(payload,u,v)
                    imagery[i*3:i*3+3] = bytes(rgb)
                    land[i] = not inferred_water(rgb)
        if tile_count!=TILES*TILES:
            raise ValueError("Installed radar frame is incomplete")

        for record in db.execute("SELECT polygon,minx,miny,maxx,maxy FROM water ORDER BY id"):
            polygon = json.loads(record[0])
            for ident,x,y in grid.points(record[1:]):
                if land[ident] and inside(x,y,polygon):
                    wet[ident] = 1
        dry = bytearray(a and not b for a,b in zip(land,wet))
        stock = InstalledAssets(workspace,db,stack)
        # Include transformed terrain assemblies. Preserve other exterior placements
        # as unsurveyed rather than infer that their footprint is empty.
        placements = local_placements(db,(-FRAME,-FRAME,FRAME,FRAME))
        for row in placements:
            extents = [json.loads(row[k]) for k in ("mesh_bounds","col_bounds") if row[k]]
            if not extents:
                continue
            envelope = tuple(f(e[i] for e in extents) for f,i in ((min,0),(min,1),(max,3),(max,4)))
            if not any(dry[i] for i,_,_ in grid.points(envelope)):
                continue
            if row["category"]!="terrain":
                for i,_,_ in grid.points(envelope):
                    if dry[i]:
                        uncertain[i] = 1
                continue
            stats["terrain_candidates"] += 1
            try:
                render,collision = survey_faces(stock,row)
                rendered = terrain_samples(grid,render,dry)
                contact = terrain_samples(grid,collision,dry)
                for ident in rendered.keys() | contact.keys():
                    if close_pair(rendered.get(ident,()),contact.get(ident,()),.15):
                        matched[ident] = 1
                    else:
                        uncertain[ident] = 1
                stats["decoded"] += 1
            except (ValueError,OSError,TypeError,KeyError,struct.error) as exc:
                errors.append({"placement":row["id"],"model":row["label"],"reason":str(exc)})
                for i,_,_ in grid.points(envelope):
                    if dry[i]:
                        uncertain[i] = 1
        stock.source.verify()
        stats["unbounded_exterior_placements"] = db.execute("""SELECT count(*)
            FROM placement p LEFT JOIN placement_spatial s ON p.id=s.id
            WHERE p.interior=0 AND p.is_lod=0 AND s.id IS NULL""").fetchone()[0]
        stats["outside_frame_exterior_placements"] = db.execute("""SELECT count(*)
            FROM placement WHERE interior=0 AND is_lod=0 AND (abs(x)>? OR abs(y)>?)""",(FRAME,FRAME)).fetchone()[0]

    layers = defaultdict(bytearray)
    for a,b,c,d in zip(land,wet,matched,uncertain):
        state = ("water-conflict" if b else "matched-sample" if c else "occupied-or-unresolved" if d
                 else "no-matched-sample") if a else "water-like-radar"
        for name in ("water-conflict","matched-sample","occupied-or-unresolved","no-matched-sample"):
            layers[name].append(state==name)
    geography = {"type":"FeatureCollection","coordinate_frame":"Project Eagle local XY",
                 "features":[{"type":"Feature","properties":{"evidence":name,
                    "status":"inferred candidate land","sample_spacing":grid.step},
                    "geometry":{"type":"Polygon","coordinates":[polygon]}}
                    for name,mask in layers.items() if name!="water-conflict"
                    for polygon in mask_runs(grid,mask)]}
    write(output/"inferred_landmass.geojson",encoded(geography))
    # Pixel states preserve the full frame, including water conflicts.
    colors = {"water-conflict":(102,158,217),"matched-sample":(56,221,188),
              "occupied-or-unresolved":(238,192,103),"no-matched-sample":(243,115,102)}
    stride = (grid.width*3+3)&~3
    bitmap = bytearray(stride*grid.width)
    for j in range(grid.width):
        for i in range(grid.width):
            pixel = j*grid.width+i
            old = imagery[pixel*3:pixel*3+3]
            color = next((colors[k] for k,v in layers.items() if v[pixel]),None)
            # Keep roads and labels visible under the evidence layers.
            rgb = [int(a*.35+b*.65) for a,b in zip(old,color)] if color else old
            pos = j*stride+i*3
            bitmap[pos:pos+3] = bytes(reversed(rgb))
    header = struct.pack("<2sI4xI",b"BM",54+len(bitmap),54)
    info = struct.pack("<IiiHHIIiiII",40,grid.width,grid.width,1,24,0,len(bitmap),0,0,0,0)
    write(output/"landmass_evidence.bmp",header+info+bitmap)
    report = dict(index_sha256=index_hash,status="inferred surface survey",spacing=grid.step,
                  radar_tiles=tile_count,terrain_source_audit=dict(stats),diagnostics=errors,
                  class_samples={k:sum(v) for k,v in layers.items()},
                  class_proxy_xy={k:sum(v)*grid.step**2 for k,v in layers.items()},
                  approved_missing_terrain_xy=None,successfully_generated_chunks=0)
    write(output/"atlas_report.json",encoded(report))
    return {k:v for k,v in report.items() if k!="diagnostics"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples-per-tile",type=int,choices=(4,8,16),default=8)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    workspace = Path(__file__).resolve().parents[1]
    output = stage_directory(workspace,args.output or workspace/"analysis/phase9c_landmass")
    output.mkdir(parents=True,exist_ok=True)
    print(json.dumps(run(workspace,output,args.samples_per_tile),indent=2))


if __name__=="__main__":
    main()
