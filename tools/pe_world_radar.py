"""Read the installed radar IMG texture data and map it onto world coordinates."""
from dataclasses import dataclass
from functools import lru_cache
from math import floor
import struct

from pe_world_formats import FormatError, child, name


@dataclass(frozen=True, slots=True)
class RadarGrid:
    size: int
    columns: int

    @property
    def tile_size(self):
        return self.size / self.columns

    def world_to_tile(self, x, y):
        col = (x+self.size/2)/self.tile_size
        row = (self.size/2-y)/self.tile_size
        i, j = floor(col), floor(row)
        if 0 <= i < self.columns and 0 <= j < self.columns:
            return j*self.columns+i, col-i, row-j
        return None

    def tile_to_world(self, tile, u=0, v=0):
        row, col = divmod(tile, self.columns)
        return ((col+u)*self.tile_size-self.size/2, self.size/2-(row+v)*self.tile_size)


def radar_texture(data):
    dictionary = child(data, 0x16)
    native = child(dictionary, 0x15) if dictionary is not None else None
    raster = child(native, 1) if native is not None else None
    if raster is None or len(raster) < 92:
        raise FormatError("missing native raster")
    gpu, = struct.unpack_from("<I", raster)
    texture_name = name(raster[8:40])
    width, height = struct.unpack_from("<2H", raster, 80)
    size, = struct.unpack_from("<I", raster, 88)
    if (gpu != 9 or raster[76:80] != b"DXT1" or (width, height) != (256, 256) or
            size != 32768 or 92+size > len(raster)):
        raise FormatError(f"unsupported radar raster {texture_name}")
    return texture_name, bytes(raster[92:92+size])


def rgb565(n):
    return ((n >> 11)*255//31, ((n >> 5)&63)*255//63, (n&31)*255//31)


@lru_cache(maxsize=16384)
def palette(a, b):
    first, second = rgb565(a), rgb565(b)
    if a > b:
        return (first, second, tuple((2*x+y)//3 for x,y in zip(first,second)),
                tuple((x+2*y)//3 for x,y in zip(first,second)))
    return first, second, tuple((x+y)//2 for x,y in zip(first,second)), (0, 0, 0)


def sample(data, x, y):
    start = ((y//4)*64+x//4)*8
    a, b, bits = struct.unpack_from("<HHI", data, start)
    index = (bits >> (2*((y%4)*4+x%4))) & 3
    return palette(a,b)[index]


def thumbnail(data, size):
    coordinates = [min(255, (2*i+1)*128//size) for i in range(size)]
    return bytes(channel for y in coordinates for x in coordinates for channel in sample(data,x,y))

