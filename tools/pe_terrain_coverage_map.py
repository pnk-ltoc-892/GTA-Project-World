"""Draw the radar reference and the verified installed dry-interior footprint."""
from argparse import ArgumentParser
from base64 import b64encode
from itertools import groupby
from pathlib import Path
from struct import pack, unpack_from
from zlib import compress, crc32

from pe_construction_ledger import W
from pe_interior_terrain import ledger_cells, piece_key, placement_key
from pe_landmass_atlas import write
from pe_prototype_patch import walk_file
from pe_road_approach import active_package
from pe_world_build import digest, file_hash, load
from pe_world_formats import ipl


def radar_png(path):
    bmp = path.read_bytes()
    size, width, height, planes, bits, compression = unpack_from("<IiiHHI",bmp,14)
    if bmp[:2] != b"BM" or (size,planes,bits,compression) != (40,1,24,0) or width != height or width <= 0:
        raise ValueError("Expected a square north-up RGB radar bitmap")
    offset = unpack_from("<I",bmp,10)[0]
    stride = (width*3+3) & ~3
    if len(bmp) < offset+height*stride:
        raise ValueError("Truncated radar bitmap")
    scanlines = bytearray()
    for y in reversed(range(height)):
        start = offset+y*stride
        bgr = bmp[start:start+width*3]
        # A subdued grayscale reference keeps the construction colors legible.
        scanlines.append(0)
        scanlines.extend((b+2*g+r)//4 for b,g,r in zip(bgr[::3],bgr[1::3],bgr[2::3]))
    def chunk(tag,data):
        return pack(">I",len(data))+tag+data+pack(">I",crc32(tag+data))
    header = pack(">IIBBBBB",width,height,8,0,0,0,0)
    return b64encode(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"IDAT",compress(scanlines))+chunk(b"IEND",b"")).decode()


def horizontal_runs(cells):
    paths = []
    for row, values in groupby(sorted(n for n in cells if isinstance(n,int)),key=lambda n:n//W):
        for _, run in groupby(enumerate(values),key=lambda p:p[1]-p[0]):
            ids = [v for _,v in run]
            paths.append(f"M{ids[0]%W} {W-1-row}h{len(ids)}v1h-{len(ids)}z")
    for key in sorted(n for n in cells if isinstance(n,str)):
        cell,slot = piece_key(key)
        y,x = divmod(cell,W)
        paths.append(f"M{x+.5*(slot%2)} {W-y-.5*(1+slot//2)}h.5v.5h-.5z")
    return "".join(paths)


def render(root):
    analysis = root/"analysis"
    current = load(analysis/"active_construction_receipt.json")
    package = active_package(root,analysis/"phase9c_construction_batch",current["manifest_sha256"])
    layer = package.manifest["coverage"]["interiors"]
    target = analysis/"phase6_working_game"
    if "terrain_manifest" in layer:
        terrain = walk_file(analysis,layer["terrain_manifest"])
    else:
        source = analysis/"phase9c_dry_interiors"
        terrain = source/load(source/"latest.json")["revision"]/"terrain_manifest.json"
    if file_hash(terrain) != layer["source"]:
        raise ValueError("Installed and staged terrain use different surveys")
    ledger = analysis/"regional_terrain_ledger.geojson"
    if file_hash(ledger) != load(analysis/"construction_inventory.json")["ledger_sha256"]:
        raise ValueError("Terrain ledger changed")
    required,_ = ledger_cells(ledger)
    staged = {k for b in load(terrain)["batches"] for k in b["cells"]}
    installed = set()
    def invalid(*reason):
        raise ValueError(str(reason))
    for f in package.manifest["files"]:
        path = walk_file(target,f["path"])
        if file_hash(path) != f["after"]:
            raise ValueError(f"Installed release differs at {path}")
        if f["path"] in layer["files"] and path.suffix==".ipl":
            for row in ipl(path.read_bytes(),invalid):
                installed.add(placement_key(*row.position[:2]))
    if len(installed) != layer["placements"] or not installed <= staged or any(piece_key(k)[0] not in required for k in staged):
        raise ValueError("Map coverage disagrees with release")
    base = radar_png(analysis/"phase9c_landmass/radar_baseline.bmp")
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1600 875"><rect width="1600" height="875" fill="#17252d"/><g fill="white" font-family="Arial,sans-serif"><text x="20" y="32" font-size="23">Project Eagle · dry-interior construction · north up</text><text x="20" y="65">Before dry-interior construction · screened missing cells</text><text x="810" y="65">Installed release {package.checksum[:12]} · {len(installed):,} terrain placements</text></g><defs><image id="radar" width="{W}" height="{W}" xlink:href="data:image/png;base64,{base}"/></defs>']
    for dx,right in ((20,False),(810,True)):
        svg.append(f'<g transform="translate({dx} 75)"><use xlink:href="#radar"/>')
        groups = ([(required.keys()-staged,"#f57c73"),(staged-installed,"#ffce63"),(installed,"#13d7af")]
                  if right else [(required,"#f57c73")])
        for cells,color in groups:
            svg.append(f'<path fill="{color}" d="{horizontal_runs(cells)}"/>')
        svg.append('</g>')
    svg.append('<g font-family="Arial,sans-serif" font-size="15"><text x="20" y="866" fill="#f57c73">Screened missing cells</text><text x="310" y="866" fill="#ffce63">Staged dry interiors</text><text x="590" y="866" fill="#13d7af">Installed dry interiors</text><text x="900" y="866" fill="white">48,000 × 48,000 game units · each panel covers the full frame</text></g></svg>')
    output = package.path.parent.parent/"terrain-coverage.svg"
    write(output,"".join(svg).encode())
    return output


if __name__=="__main__":
    ArgumentParser(description=__doc__).parse_args()
    print(render(Path(__file__).resolve().parents[1]))
