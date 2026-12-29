"""Planned streets on roads that already stand are cut away, and joins find earlier roads."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules")]
import earlier_roads  # noqa: E402
import near_ground  # noqa: E402
import standing_streets as streets  # noqa: E402


class Standing(unittest.TestCase):
    line = dict(type="road", points=[[0., 0.], [400., 0.]], heights=[10., 10.])

    def test_street_on_a_standing_road_goes(self):
        self.assertEqual([], streets.rests(self.line, lambda x, y: [12.]))

    def test_crossing_and_far_lower_road_stay(self):
        self.assertIsNone(streets.rests(self.line, lambda x, y: [10.] if 190 < x < 206 else []))
        self.assertIsNone(streets.rests(self.line, lambda x, y: [-5.]))  # it passes far below

    def test_only_the_missing_part_is_kept(self):
        (points, heights), = streets.rests(self.line, lambda x, y: [10.] if x < 100 or x > 300 else [])
        self.assertTrue(100 <= points[0][0] < 112 and 288 < points[-1][0] <= 300)
        self.assertEqual(len(points), len(heights))

    def test_ends_take_the_standing_road_s_height(self):
        line = dict(self.line, heights=[10., 10.])
        streets.settle(line, lambda x, y: [6.5] if x < 1 else [])
        self.assertEqual([6.5, 10.], line["heights"])


class Earlier(unittest.TestCase):
    def test_height_and_triangles_of_earlier_roads(self):
        face = ((0., 0., 5.), (30., 0., 5.), (0., 30., 8.))
        with mock.patch.dict(earlier_roads._cells, {(0, 0): [face]}, clear=True):
            self.assertAlmostEqual(6., earlier_roads.heights(5, 10)[0])
            self.assertEqual([], earlier_roads.heights(39, 39))
            self.assertEqual([face], earlier_roads.around(50, 5, 20))


class Gap(unittest.TestCase):
    def test_a_gap_in_the_ground_is_not_a_height(self):
        ground = lambda x, y: -20. if y > 3 else 25.
        rows = near_ground.walk([[0., 0.], [60., 0.]], [25., 25.])
        self.assertTrue(all(a == (22., 28.) for a in near_ground.band(rows, ground, 6.5)))
        roads = {"A": dict(type="road", points=[[0., 0.], [60., 0.]], heights=[25., 25.])}
        self.assertEqual([], near_ground.junctions(roads, ground, []))


if __name__ == "__main__":
    unittest.main()
