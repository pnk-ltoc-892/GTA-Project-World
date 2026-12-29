"""The Real-map: shapes land where they should and nothing else changes."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_map_install as install  # noqa: E402
import pe_real_map as real  # noqa: E402
from pe_map_correct import encode  # noqa: E402
from pe_world_radar import sample  # noqa: E402

SEA = (115, 134, 173)


class RealMap(unittest.TestCase):
    def test_a_square_lands_at_its_place(self):
        got = real.paint([{"kind": "building", "area": [[0, 0], [100, 0], [100, -100], [0, -100]]}])
        self.assertEqual(set(got), {48*96+48})  # just south-east of the map's middle
        self.assertAlmostEqual(len(got[48*96+48]), (100*real.PX)**2, delta=110)
        self.assertIn((5, 5), got[48*96+48])

    def test_a_road_crosses_tiles_at_its_width_and_wins(self):
        got = real.paint([{"kind": "light green", "area": [[-300, 60], [300, 60], [300, 20], [-300, 20]]}, {"kind": "road", "line": [[-200, 40], [200, 40]], "width": 14}])
        self.assertEqual(set(got), {47*96+47, 47*96+48})
        column = [c for (x, _), c in got[47*96+48].items() if x == 20]
        self.assertAlmostEqual(column.count((0, 0, 0)), 14*real.PX, delta=1)
        self.assertGreater(column.count(real.COLOURS["light green"]), 5)

    def test_untouched_blocks_keep_their_bytes(self):
        rows, data = [[SEA]*256 for _ in range(256)], encode([SEA]*16)*4096
        new = real.redrawn(rows, data, {(9, 6): (0, 0, 0)})
        self.assertEqual([n for n in range(4096) if new[8*n:8*n+8] != data[8*n:8*n+8]], [64+2])
        self.assertLess(sum(sample(new, 9, 6)[:3]), 40)
        self.assertGreater(sum(sample(new, 8, 4)[:3]), 380)

    def test_the_game_gets_the_real_map_over_the_corrected_one(self):
        self.assertEqual(install.pictures({1: b"corrected", 2: b"corrected"}, {2: b"real", 3: b"real"}), {1: b"corrected", 2: b"real", 3: b"real"})

    def test_shapes_off_the_map_are_ignored(self):
        self.assertFalse(real.paint([{"kind": "road", "area": [[30000, 0], [30100, 0], [30100, 100]]}]))


if __name__ == "__main__":
    unittest.main()
