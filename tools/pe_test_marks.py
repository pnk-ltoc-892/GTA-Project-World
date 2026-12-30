"""Shows on the game's pause map which regions are ready to test: pe_test_marks.py [list]

  TEST     green border, the map keeps its colours: built, only small things are missing
  PARTLY   yellow border and stripes: most of it stands; the pink parts and known faults are to be skipped
  TO BUILD blue border and stripes: kept, a large part is still to be built; test it after its round
  REMOVED  red: removed by the owner, waits in later/

The state follows from what each region still lacks (facts in latest.json.gz), so it changes by itself after a region is built. BY_HAND holds
what the numbers can't tell. pe_map_install.py draws the marks into the map images; --no-regions leaves them out. A map image is a DXT1
picture of 64 x 64 blocks; the marks change whole blocks (7.8 units), so nothing has to be drawn again.
"""
from functools import lru_cache
from math import floor, hypot
from pathlib import Path
from struct import pack_into, unpack_from
import gzip
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
import pe_map_regions as areas  # noqa: E402

BY_HAND = {35: ("PARTLY", "pale roads, unfinished junctions and holes in the ground (NR20, NR21, NR23)")}
COLOUR = {"TEST": (60, 220, 90), "PARTLY": (255, 205, 0), "TO BUILD": (40, 150, 255), "REMOVED": (235, 30, 30)}
UNIT = 500/64  # one block
EDGE, FONT = 22., 3  # half of a border; blocks of one dot of a letter
MANY = 100  # in a region with fewer buildings than this, missing ones alone don't make it one to skip
GLYPHS = {"T": "01017f0101", "E": "7f49494941", "S": "4649494931", "P": "7f09090906", "A": "7e1111117e", "R": "7f09192946", "L": "7f40404040", "Y": "0708700807", "K": "7f08142241", "I": "00417f4100",
          "0": "3e5149453e", "1": "00427f4000", "2": "4261514946", "3": "2141454b31", "4": "1814127f10", "5": "2745454539", "6": "3c4a494930", "7": "0171090503", "8": "3649494936", "9": "064949291e", " ": "0000000000",
          "B": "7f49494936", "U": "3f4040403f", "D": "7f4141221c", "O": "3e4141413e", "M": "7f020c027f", "V": "1f2040201f"}


def state(region, facts, choice):
    """(state, reason) of a region."""
    if choice == "remove":
        return "REMOVED", ""
    if region in BY_HAND:
        return BY_HAND[region]
    roads, houses = [facts["stands"][0], facts["build"][0]], facts["buildings"]
    share = lambda q: q[1]/sum(q) if sum(q) else 0
    if max(share(roads), share(houses) if houses[1] >= 30 and houses[1] > .25*sum(houses) and sum(houses) >= MANY else 0) > .3:
        return "TO BUILD", f"{roads[1]:.0f} km of roads and {houses[1]} buildings to build"
    if share(roads) > .08 or houses[1] > .12*sum(houses):
        return "PARTLY", f"{roads[1]:.1f} km of roads and {houses[1]} buildings to build"
    return "TEST", ""


def states():
    facts, choice = json.loads(gzip.decompress((areas.STORE/"latest.json.gz").read_bytes()))["facts"], areas.choice()
    return {r["id"]: state(r["id"], facts[str(r["id"])], choice.get(str(r["id"]))) for r in areas.regions()}


rgb = lambda v: ((v >> 11)*255//31, (v >> 5 & 63)*255//63, (v & 31)*255//31)
low = lambda c: (round(c[0]*31/255) << 11) | (round(c[1]*63/255) << 5) | round(c[2]*31/255)


@lru_cache(None)
def mixed(v, colour, part):
    return low(tuple(a+(b-a)*part for a, b in zip(rgb(v), colour)))


def tint(data, at, colour, part):
    """Moves the colours of one block towards another colour; what the block shows stays readable."""
    a, b, bits = unpack_from("<2HI", data, at)
    new, old, clear = mixed(a, colour, part), mixed(b, colour, part), a <= b
    if new == old:
        bits = bits if clear and any(bits >> s & 3 == 3 for s in range(0, 32, 2)) else 0
    elif (new <= old) != clear:  # the order of the two colours tells how the others are mixed, so it has to stay
        new, old = old, new
        bits = sum(((bits >> s & 3) ^ (1 if not clear or bits >> s & 3 < 2 else 0)) << s for s in range(0, 32, 2))
    pack_into("<2HI", data, at, new, old, bits)


def solid(data, at, colour):
    pack_into("<2HI", data, at, low(colour), low(colour), 0)


@lru_cache(200000)
def mean(a, b, bits):
    """Average colour of a block. Flat colours are often stored as a mix of two very different ones, so the ends alone mislead."""
    parts = (0, 1, 1/3, 2/3) if a > b else (0, 1, .5, 1)
    part = sum(parts[bits >> s & 3] for s in range(0, 32, 2))/16
    return tuple(round(u+(v-u)*part) for u, v in zip(rgb(a), rgb(b)))


def look(data, at):
    return mean(*unpack_from("<2HI", data, at))


class Map:
    """The map images as one field of blocks. read(tile) gives the picture of a map image."""
    def __init__(self, read):
        self.read, self.new = read, {}

    def block(self, i, j):
        t = (j >> 6)*96+(i >> 6)
        if t not in self.new:
            self.new[t] = bytearray(self.read(t))
        return self.new[t], ((j & 63)*64+(i & 63))*8


cell = lambda x, y: (floor((x+24000)/UNIT), floor((24000-y)/UNIT))


def filled(rings):
    """Blocks inside the outlines."""
    rows = {}
    for ring in rings:
        for (ax, ay), (bx, by) in zip(ring, ring[1:]+ring[:1]):
            if ay != by:
                (ax, ay), (bx, by) = sorted(((ax, ay), (bx, by)), key=lambda p: -p[1])
                for j in range(floor((24000-ay)/UNIT+.5), floor((24000-by)/UNIT+.5)):
                    y = 24000-(j+.5)*UNIT
                    rows.setdefault(j, []).append(ax+(bx-ax)*(ay-y)/(ay-by))
    for j, xs in rows.items():
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            for i in range(floor((a+24000)/UNIT+.5), floor((b+24000)/UNIT+.5)):
                yield i, j


def border(rings):
    reach, out = int(EDGE/UNIT)+1, set()
    for ring in rings:
        for (ax, ay), (bx, by) in zip(ring, ring[1:]+ring[:1]):
            n = max(1, round(hypot(bx-ax, by-ay)/8))
            for k in range(n):
                x, y = ax+(bx-ax)*k/n, ay+(by-ay)*k/n
                i, j = cell(x, y)
                out |= {(i+a, j+b) for a in range(-reach, reach+1) for b in range(-reach, reach+1) if hypot(a, b)*UNIT <= EDGE}
    return out


def letters(text):
    """Dots of a text, from its upper left corner."""
    return {(n*6+c, r) for n, ch in enumerate(text) for c in range(5) for r in range(7) if int(GLYPHS[ch][2*c:2*c+2], 16) >> r & 1}


def spot(field, at, wide, high):
    """The place near the middle of a region where a label hides the fewest roads and houses."""
    ci, cj = cell(*at)
    busy = lambda i, j: (lambda c: max(c) < 60 or min(c) > 225)(look(*field.block(i, j)))
    def cost(p):
        i, j = p
        return sum(busy(i+a, j+b) for a in range(0, wide, 6) for b in range(0, high, 4))+hypot(i+wide/2-ci, j+high/2-cj)/25
    return min(((ci-wide//2+a, cj-high//2+b) for a in range(-75, 76, 15) for b in range(-75, 76, 15)), key=cost)


def marked(read):
    """{map image: picture} with the marks. read(tile) gives the picture without them."""
    field, state_of = Map(read), states()
    regions = sorted(areas.regions(), key=lambda r: tuple(COLOUR).index(state_of[r["id"]][0]))
    places = {r["id"]: (lambda text: (text, spot(field, r["at"], len(text)*6*FONT, 7*FONT)))(f"{r['id']} {state_of[r['id']][0]}") for r in regions}
    for r in regions:
        kind = state_of[r["id"]][0]
        for i, j in filled(r["rings"]) if kind != "TEST" else ():
            data, at = field.block(i, j)
            c = look(data, at)
            stripe = (i+j) % 48 < (8 if kind == "REMOVED" else 5 if kind == "TO BUILD" else 3)
            if c[2] > c[0]+30 and c[2] > c[1]+14:  # water stays water
                continue
            if stripe or kind == "REMOVED":
                tint(data, at, COLOUR[kind], .7 if stripe else .38)
    for r in regions:
        for q in border(r["rings"]):
            solid(*field.block(*q), COLOUR[state_of[r["id"]][0]])
    for r in regions:
        text, (i, j) = places[r["id"]]
        dots = {(i+c*FONT+a, j+d*FONT+b) for c, d in letters(text) for a in range(FONT) for b in range(FONT)}
        for a, b in {(a+u, b+v) for a, b in dots for u in (-1, 0, 1) for v in (-1, 0, 1)}-dots:
            solid(*field.block(a, b), (8, 20, 32))
        for q in dots:
            solid(*field.block(*q), (255, 255, 255))
    return {t: bytes(d) for t, d in field.new.items() if bytes(d) != read(t)}


if __name__ == "__main__":
    names = {r["id"]: r["name"] for r in areas.regions()}
    for kind in COLOUR:
        rows = [(n, why) for n, (k, why) in states().items() if k == kind]
        print(f"{kind} ({len(rows)})")
        for n, why in rows:
            print(f"  {n:2} {names[n]}{': '+why if why else ''}")
