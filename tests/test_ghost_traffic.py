"""Only traffic lines without any road may be put out of use."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_ghost_traffic as ghost


def line(*xs):
    points = {n: (x, 0., 0.) for n, x in enumerate(xs)}
    return points, {n: [k for k in (n-1, n+1) if k in points] for n in points}


class Ghosts(unittest.TestCase):
    def test_a_long_run_without_road_goes_and_the_road_stays(self):
        points, links = line(*range(0, 1000, 20))
        self.assertEqual(set(range(20, 30)), ghost.ghosts(points, links, set(range(20, 30))))

    def test_a_short_gap_stays(self):
        points, links = line(*range(0, 1000, 20))
        self.assertEqual(set(), ghost.ghosts(points, links, {20, 21, 22}))

    def test_a_scrap_between_ghosts_goes_too(self):
        points, links = line(*range(0, 1000, 20))
        self.assertEqual(set(range(20, 40)), ghost.ghosts(points, links, set(range(20, 28)) | set(range(31, 40))))

    def test_the_last_bit_before_the_original_land_goes_too(self):
        points, links = line(*range(0, 1000, 20))
        self.assertEqual(set(range(20, 34)), ghost.ghosts(points, links, set(range(20, 30)), set(range(20, 34))))

    def test_a_short_road_of_its_own_stays(self):
        points, links = line(0, 20, 40)
        self.assertEqual(set(), ghost.ghosts(points, links, set()))

    def test_a_one_way_line_into_nothing_ends_at_the_last_junction(self):
        ahead = {1: {2}, 2: {3, 9}, 3: {4}, 4: {5}, 5: {6}, 9: {1}}
        self.assertEqual({3, 4}, ghost.without_end(ahead, {5, 6}))

    def test_a_two_way_line_stays(self):
        self.assertEqual(set(), ghost.without_end({1: {2}, 2: {1, 3}, 3: {2, 4}}, {4}))

    def test_bare(self):
        self.assertFalse(ghost.bare(lambda x, y: 1 if x > 5 else 0, 0, 0))
        self.assertTrue(ghost.bare(lambda x, y: 3 if x > 5 else 0, 0, 0))


if __name__ == "__main__":
    unittest.main()
