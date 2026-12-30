from pathlib import Path
import sys
import unittest

sys.path[:0] = [str(Path(__file__).resolve().parents[1]/"tools")]
from pe_original_blocks import borrowed, even, look_of, loops


class OriginalBlocks(unittest.TestCase):
    def test_the_edge_of_some_ground_is_one_outline(self):
        self.assertEqual([[0, 1, 2, 3]], loops([(0, 1, 2), (0, 2, 3)]))

    def test_two_pieces_that_touch_in_a_point_are_two_outlines(self):
        self.assertEqual([[0, 1, 2], [2, 3, 4]], sorted(sorted(r) for r in loops([(0, 1, 2), (2, 3, 4)])))

    def test_points_on_a_straight_line_go(self):
        self.assertEqual([(0, 0), (10, 0), (10, 10), (0, 10)], even([(0, 0), (5, 0), (10, 0), (10, 10), (0, 10)]))

    def test_original_pavement_and_roadway(self):
        self.assertEqual(["road", "road", "pave"], [look_of(t, {"dt_x"}) for t in ("pchroaddark1", "DT_x", "image")])

    def test_other_regions_have_no_original_streets(self):
        self.assertEqual([], borrowed("no-such-region")["faces"])


if __name__ == "__main__":
    unittest.main()
