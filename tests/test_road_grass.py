from pathlib import Path
from struct import pack, pack_into
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))

import pe_road_grass as G
from pe_paths import Surface

LAND = [(0, 0, 0), (4, 0, 0), (0, 4, 0), (30, 0, 0), (34, 0, 0), (30, 4, 0)]


def solid():
    raw = bytearray(124+6*len(LAND)+16)
    raw[:4] = b"COL3"
    pack_into("<H", raw, 76, 2)
    pack_into("<2I", raw, 96, 120, 120+6*len(LAND))
    for k, p in enumerate(LAND):
        raw[124+6*k:130+6*k] = pack("<3h", *(v*128 for v in p))
    for k in range(2):
        raw[124+6*len(LAND)+8*k:132+6*len(LAND)+8*k] = pack("<3H2B", 3*k, 3*k+1, 3*k+2, 9, 77)
    return bytes(raw)


def road(z):
    return Surface([dict(p=[(-5, -5, z), (15, -5, z), (-5, 15, z)], lift=(0, 0, 0), look="road")])


class GrassTests(unittest.TestCase):
    def test_only_ground_below_a_low_road_changes(self):
        old = solid()
        new, count, area = G.plain(old, (0, 0, 0), road(.5), {9}, 26)
        self.assertEqual((count, area), (1, 8.))
        self.assertEqual([r[3:] for r in G.Solid(bytearray(new)).rows()], [(26, 77), (9, 77)])
        self.assertEqual(sum(a != b for a, b in zip(old, new)), 1)

    def test_ground_under_a_high_bridge_or_level_with_the_road_keeps_its_plants(self):
        for z in (0., 6., -1.):
            self.assertEqual(G.plain(solid(), (0, 0, 0), road(z), {9}, 26)[1], 0)

    def test_other_surfaces_stay(self):
        self.assertEqual(G.plain(solid(), (0, 0, 0), road(.5), {8}, 26)[1], 0)


if __name__ == "__main__":
    unittest.main()
