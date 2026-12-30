import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_sea_border as border  # noqa: E402


class SeaBorder(unittest.TestCase):
    way = [(0, 0), (1000, 0), (2000, 0)]

    def test_a_road_over_the_sea_ends_before_both_shores(self):
        parts = border.Sea(self.way).split([(1000, -600), (1000, 600)])
        self.assertEqual(len(parts), 2)
        self.assertLessEqual(parts[0][-1][1], -border.WIDTH/2-border.AHEAD+1)
        self.assertGreaterEqual(parts[1][0][1], border.WIDTH/2+border.AHEAD-1)

    def test_a_road_far_from_the_sea_stays_whole(self):
        parts = border.Sea(self.way).split([(0, 500), (2000, 500)])
        self.assertEqual((parts[0][0], parts[0][-1], len(parts)), ((0, 500), (2000, 500), 1))

    def test_what_lies_north_waits(self):
        self.assertTrue(border.beyond(1000, 300, self.way))
        self.assertFalse(border.beyond(1000, -300, self.way))


if __name__ == "__main__":
    unittest.main()
