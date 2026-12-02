"""Extract review candidates from bounded windows of the installed radar."""
from collections import Counter
from functools import lru_cache
from math import ceil, floor, hypot

from pe_asset_registry import digest
from pe_world_radar import RadarGrid, sample

NEIGHBORS = ((0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1))


def thin(mask):
    mask = set(mask)
    for _ in range(512):
        changes = 0
        for first in (True,False):
            remove = []
            for x,y in mask:
                ring = [(x+dx,y+dy) in mask for dx,dy in NEIGHBORS]
                if not 2 <= sum(ring) <= 6 or sum(not a and b for a,b in zip(ring,ring[1:]+ring[:1])) != 1:
                    continue
                n,_,e,_,s,_,w,_ = ring
                keep = ((n and e and s) or (e and s and w)) if first else (
                    (n and e and w) or (n and s and w))
                if not keep:
                    remove.append((x,y))
            mask.difference_update(remove)
            changes += len(remove)
        if not changes:
            return mask
    raise ValueError("radar thinning failed to converge")


def chains(mask):
    graph = {}
    for x,y in mask:
        neighbors = []
        for dx,dy in NEIGHBORS:
            if (x+dx,y+dy) not in mask:
                continue
            if dx and dy and ((x+dx,y) in mask or (x,y+dy) in mask):
                continue
            neighbors.append((x+dx,y+dy))
        graph[x,y] = neighbors
    visited = set()
    starts = sorted(graph,key=lambda p:(len(graph[p])==2,p))
    for start in starts:
        for neighbor in graph[start]:
            edge = frozenset((start,neighbor))
            if edge in visited:
                continue
            path = [start,neighbor]
            visited.add(edge)
            while len(graph[path[-1]])==2:
                following = next(p for p in graph[path[-1]] if p!=path[-2])
                edge = frozenset((path[-1],following))
                if edge in visited:
                    break
                path.append(following)
                visited.add(edge)
            yield path


def simplify(path):
    result = [path[0]]
    for a,b,c in zip(path,path[1:],path[2:]):
        if (b[0]-a[0],b[1]-a[1]) != (c[0]-b[0],c[1]-b[1]):
            result.append(b)
    return result + [path[-1]]


def extract(world, bounds, settings, controls, color=None):
    if not settings.get("calibration",{}).get("orientation_validated"):
        raise ValueError("radar coordinate transform lacks landmark validation")
    grid = RadarGrid(settings["size"],settings["columns"])
    half, pixel = grid.size/2, grid.tile_size/256
    x0,y0,x1,y1 = bounds
    left,top = floor((x0+half)/pixel),floor((half-y1)/pixel)
    right,bottom = ceil((x1+half)/pixel),ceil((half-y0)/pixel)
    if not (0<=left<right<=grid.columns*256 and 0<=top<bottom<=grid.columns*256):
        raise ValueError("bounds must be within calibrated radar extent")
    if (right-left)*(bottom-top)>400_000:
        raise ValueError("extract at most 400,000 native pixels per review window")

    @lru_cache(maxsize=32)
    def tile(column,row):
        key = row*grid.columns+column
        entry = world.execute("""
            SELECT payload FROM radar_tile JOIN radar_raster USING(digest) WHERE tile=?
        """,(key,)).fetchone()
        if entry is None:
            raise ValueError(f"missing radar tile {key}")
        return entry[0]

    def pixel_color(x,y):
        return sample(tile(x//256,y//256),x%256,y%256)

    def world_color(x,y):
        i,j = floor((x+half)/pixel),floor((half-y)/pixel)
        return pixel_color(i,j) if left<=i<right and top<=j<bottom else None

    def bucket(rgb):
        return tuple(c//24*24+12 for c in rgb)

    positive, negative = Counter(), Counter()
    for a,b in controls:
        dx,dy = b[0]-a[0],b[1]-a[1]
        length = hypot(dx,dy)
        if length<1:
            continue
        x,y = (a[0]+b[0])/2,(a[1]+b[1])/2
        center = world_color(x,y)
        if center is not None:
            positive[bucket(center)] += 1
        for d in (-20,20):
            other = world_color(x-d*dy/length,y+d*dx/length)
            if other is not None:
                negative[bucket(other)] += 1
    choices = sorted((-(n/max(sum(positive.values()),1)-negative[c]/max(sum(negative.values()),1)),c)
                     for c,n in positive.items() if n>=5)
    if color is None:
        if not choices or choices[0][0] > -.12:
            raise ValueError("radar palette calibration inconclusive; select a reviewed RGB color")
        color = choices[0][1]
    if len(color)!=3 or any(not 0<=c<=255 for c in color):
        raise ValueError("radar color must have three RGB channels from 0–255")
    mask = {(x,y) for y in range(top,bottom) for x in range(left,right)
            if max(abs(a-b) for a,b in zip(pixel_color(x,y),color)) <= 16}
    # Close a one-pixel horizontal or vertical break without broad dilation.
    mask |= {(x+1,y) for x,y in mask if (x+2,y) in mask}
    mask |= {(x,y+1) for x,y in mask if (x,y+2) in mask}
    if len(mask) > (right-left)*(bottom-top)*.60:
        raise ValueError("radar threshold covers more than 60% of the window")
    pixel_paths = [simplify(p) for p in chains(thin(mask)) if len(p)>=6]
    metadata = {"bounds":bounds,"color":list(color),"tolerance":16,"pixel_game_units":pixel,
                "positive_samples":sum(positive.values()),"offset_samples":sum(negative.values()),
                "palette_control":"FLA4 centerlines with sampled physical controls where available",
                "junction_policy":"pixel chain branches only; grade and connectivity unverified"}
    features = []
    for path in pixel_paths:
        points = [[(x+.5)*pixel-half,half-(y+.5)*pixel,None] for x,y in path]
        features.append({"id":"radar:"+digest([metadata,path]),"points":points,
                         "confidence":"low","evidence":metadata})
    return features,metadata
