"""Two ground plans with different points along their border stay closed when a road moves the ground there."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from pe_road_cut import stitched


def turn(points, t):
    (ax, ay), (bx, by), (cx, cy) = (points[i][:2] for i in t)
    return (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)


class GroundSeams(unittest.TestCase):
    def setUp(self):
        # below the line y = 0 one long edge from 0 to 1, whose right end has moved up; above it the other plan has 3 and 4 there
        self.points = [(0., 0., 5.), (30., 0., 8.), (15., -20., 5.), (10., 0., 5.), (20., .04, 5.)]
        self.weights = [{"grass": 1.}, {"sand": 1.}, {}, {}, {}]

    def test_the_long_edge_takes_over_the_points(self):
        changed = {0: [(1, 0, 2)]}
        self.assertEqual(2, stitched(changed, [(1, 0, 2)], self.points, self.weights, {0, 1, 3, 4}))
        self.assertEqual(3, len(changed[0]))
        places = {self.points[i][:3] for t in changed[0] for i in t}
        self.assertTrue({(10., 0., 5.), (20., .04, 5.)} <= places)
        self.assertTrue(all(turn(self.points, t)*turn(self.points, (1, 0, 2)) > 0 for t in changed[0]))
        self.assertEqual(len(self.points), len(self.weights))
        self.assertAlmostEqual(2/3, self.weights[-2]["sand"] if self.points[-2][0] == 20. else self.weights[-1]["sand"])

    def test_a_triangle_that_only_moved_is_split_too(self):
        changed = {0: [0]}
        stitched(changed, [(1, 0, 2)], self.points, self.weights, {0, 1, 3, 4})
        self.assertEqual(3, len(changed[0]))

    def test_nothing_happens_where_the_edge_already_fits(self):
        self.points[1] = (30., 0., 5.)
        changed = {0: [(1, 0, 2)]}
        self.assertEqual(0, stitched(changed, [(1, 0, 2)], self.points, self.weights, {0, 1, 3, 4}))
        self.assertEqual({0: [(1, 0, 2)]}, changed)

    def test_a_sliver_along_the_border_is_left_alone(self):
        self.points[2] = (10., -.05, 6.)
        changed = {0: [(1, 0, 2)]}
        self.assertEqual(0, stitched(changed, [(1, 0, 2)], self.points, self.weights, {0, 1, 3, 4}))


if __name__ == "__main__":
    unittest.main()
