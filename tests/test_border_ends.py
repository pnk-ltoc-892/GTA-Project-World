"""Streets of two regions meet at one place, height and direction."""
from math import hypot
from pathlib import Path
import copy
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules")]
import border_ends as border  # noqa: E402

BUILT = {"OLD": dict(type="road", points=[(-200., 0.), (0., 0.)], z=[5., 7.]), "SIDE": dict(type="road", points=[(-200., 0.), (-200., 90.)], z=[5., 5.])}


class Border(unittest.TestCase):
    def test_only_open_ends_count(self):
        self.assertEqual([("OLD", 0.), ("SIDE", 90.)], sorted((e[5], e[1]) for e in border.outer(BUILT)))

    def test_one_street_goes_on_straight_at_the_same_height(self):
        streets = {"A": dict(type="road", points=[[100., 80.], [10., 8.], [1., 1.]], heights=[12., 9., 8.5])}
        done, _ = border.join(streets, border.outer(BUILT))
        self.assertEqual(1, len(done))
        self.assertEqual(([0., 0.], 7.), (list(streets["A"]["points"][-1]), streets["A"]["heights"][-1]))
        self.assertEqual([14., 0.], streets["A"]["points"][-2])
        before = copy.deepcopy(streets)
        self.assertEqual([], border.join(streets, border.outer(BUILT))[0])  # a second run changes nothing
        self.assertEqual(before, streets)

    def test_several_streets_meet_inside_and_one_piece_leads_there(self):
        streets = {"A": dict(type="road", points=[[0., 0.], [0., 200.]], heights=[8., 8.]), "B": dict(type="street", points=[[90., -150.], [0., 0.]], heights=[9., 8.])}
        border.join(streets, border.outer(BUILT))
        self.assertEqual(streets["A"]["points"][0], streets["B"]["points"][-1])
        piece = streets["meet-old"]
        self.assertEqual(([0., 0.], 7.), (list(piece["points"][0]), piece["heights"][0]))
        self.assertEqual(piece["points"][-1], streets["A"]["points"][0])
        self.assertEqual(piece["heights"][-1], streets["A"]["heights"][0])
        self.assertGreater(hypot(*piece["points"][-1]), 26)
        self.assertEqual([], border.join(streets, border.outer(BUILT))[0])

    def test_near_ends_are_only_listed(self):
        streets = {"A": dict(type="road", points=[[20., 0.], [200., 0.]], heights=[8., 8.])}
        done, near = border.join(streets, border.outer(BUILT))
        self.assertEqual(([], 1), (done, len(near)))

    def test_a_third_street_ends_on_the_outer_edge_of_a_bend(self):
        two = {"A": dict(type="road", points=[(0., 0.), (-100., 100.)], z=[4., 4.]), "B": dict(type="road", points=[(-100., -100.), (0., 0.)], z=[4., 4.])}
        rim = [((6., -20.), (6., 20.)), ((-6., 20.), (-6., -20.))]
        (x, y, z, way, *_), = border.bends(two, rim)
        self.assertEqual((6., 0., 4.), (round(x, 6), round(y, 6), z))
        self.assertEqual((1., 0.), (round(way[0], 6), round(way[1], 6)))

    def test_a_street_that_misses_its_original_road_is_reported(self):
        from loose_ends import missed
        edges = {"A": dict(points=[(0., 0.), (50., 0.)], z=[5.1, 9.])}
        self.assertEqual([], missed({"A": (0, 0, 5.)}, {"A": 0}, edges))
        self.assertEqual([("A", (0, 0), 0., 1.1)], missed({"A": (0, 0, 4.)}, {"A": 0}, edges))
        self.assertEqual([], missed({"B": (0, 0, 4.)}, {"A": 0}, edges))  # taken out of the plan


if __name__ == "__main__":
    unittest.main()
