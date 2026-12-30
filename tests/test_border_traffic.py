"""Streets that meet at a region border: traffic goes on, or waits for the region that isn't built."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from pe_paths import border, off_road, one_point


def road(region, *spots):
    points = {(region, "car", n): (*p, True, 0) for n, p in enumerate(spots)}
    keys = list(points)
    return points, [(a, b, 1, 1) for a, b in zip(keys, keys[1:])]


class BorderTraffic(unittest.TestCase):
    def setUp(self):
        self.a, self.la = road("a", (0., 0., 5.), (50., 0., 5.))

    def test_two_street_ends_are_joined_once(self):
        b, lb = road("b", (50.5, 0., 5.1), (90., 0., 5.))
        more, waiting = border({**self.a, **b}, self.la+lb, [])
        self.assertEqual([frozenset(k[:2]) for k in more], [frozenset((("a", "car", 1), ("b", "car", 0)))])
        self.assertEqual((1, 1), more[0][2:])
        self.assertEqual(set(), waiting)

    def test_an_end_beside_a_built_street_joins_it(self):
        b, lb = road("b", (55., -40., 5.), (55., 0., 5.), (55., 40., 5.))
        more, _ = border({**self.a, **b}, self.la+lb, [])
        self.assertEqual([(("a", "car", 1), ("b", "car", 1), 1, 1)], more)

    def test_a_road_far_above_is_not_joined(self):
        b, lb = road("b", (50., 0., 12.), (90., 0., 12.))
        self.assertEqual([], border({**self.a, **b}, self.la+lb, [])[0])

    def test_an_end_waits_only_for_a_planned_road(self):
        self.assertEqual({("a", "car", 1)}, border(self.a, self.la, [(52., 1.)])[1])
        self.assertEqual(set(), border(self.a, self.la, [(80., 1.)])[1])

    def test_two_points_on_one_place_become_one(self):
        b, lb = road("b", (50., 0., 5.), (90., 0., 5.))
        points, links = {**self.a, **b}, self.la+lb
        points, links = one_point(points, links+border(points, links, [])[0])
        self.assertEqual(3, len(points))
        self.assertEqual(2, len(links))
        self.assertTrue(all(k in points for l in links for k in l[:2]))

    def test_a_street_beginning_on_a_point_of_the_game_uses_that_point(self):
        links = [*self.la, (("a", "car", 0), (7, 35), 1, 1)]
        points, links = one_point(self.a, links, place_of={(7, 35): (.1, .1, 4.)}.get)
        self.assertEqual([("a", "car", 1)], list(points))
        self.assertEqual([{(7, 35), ("a", "car", 1)}], [set(l[:2]) for l in links])

    def test_tracks_have_no_traffic(self):
        self.assertEqual([True, True, False, False], [off_road(n) for n in ("link-tr-z6prv-a", "TR-6BR3C-b1", "link-or-trwt0-a", "hw10")])


class Corners(unittest.TestCase):
    def test_two_corners_of_one_junction_that_fall_together_become_one(self):
        points = {("r", "walk", n): (x, 0., 1., False, 16) for n, x in (("a", 0.), ("b", 1.1), ("c", 9.))}
        points, links = one_point(points, [(("r", "walk", "a"), ("r", "walk", "b"), 1, 1), (("r", "walk", "b"), ("r", "walk", "c"), 1, 1)])
        self.assertEqual((2, 1), (len(points), len(links)))


if __name__ == "__main__":
    unittest.main()
