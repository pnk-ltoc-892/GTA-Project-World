"""Our roads take over the bends of the original game's roads."""
from math import atan2, degrees, hypot, pi, radians
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]

import pe_curves as C

FLAT = lambda x, y: 10.


def road(points, kind="road", **more):
    return dict(type=kind, points=[list(p) for p in points], heights=[10.+k for k in range(len(points))], **more)


class Bends(unittest.TestCase):
    def test_a_bend_starts_and_ends_on_the_two_straights(self):
        for turn in (radians(40), radians(-85), radians(120)):
            pts, a, c, radius = C.pick("road", turn, 150., 150.)
            x, y = pts[-1]
            self.assertLess(hypot(x-a-c*__import__("math").cos(turn), y-c*__import__("math").sin(turn)), .01)
            self.assertTrue(0 < a <= 150 and 0 < c <= 150)
            self.assertGreater(radius, 25)

    def test_a_sharp_corner_becomes_round_and_its_ends_stay(self):
        streets = dict(a=road([(0, 0), (100, 0), (200, 0), (200, 100), (200, 200)]))
        before = C.tightest([tuple(p) for p in streets["a"]["points"]])
        done = C.fit(streets, {}, FLAT)
        row = streets["a"]
        self.assertEqual(1, len(done))
        self.assertLess(before, 15)
        self.assertGreater(C.tightest([tuple(p) for p in row["points"]]), 30)
        self.assertEqual(([0, 0], [200, 200]), (row["points"][0], row["points"][-1]))
        self.assertEqual(len(row["points"]), len(row["heights"]))
        self.assertEqual((10., 14.), (row["heights"][0], row["heights"][-1]))
        self.assertEqual([], C.fit(streets, {}, FLAT))  # a second run changes nothing

    def test_pieces_that_go_on_as_each_other_bend_as_one(self):
        streets = dict(a=road([(0, 0), (60, 0), (120, 0)]), b=road([(120, 0), (120, 60), (120, 120)]))
        C.fit(streets, {}, FLAT)
        self.assertEqual(streets["a"]["points"][-1], streets["b"]["points"][0])
        whole = [tuple(p) for p in streets["a"]["points"]+streets["b"]["points"][1:]]
        self.assertGreater(C.tightest(whole), 30)

    def test_a_side_street_that_ends_a_little_beside_the_meeting_point_keeps_it(self):
        streets = dict(a=road([(0, 0), (60, 0), (120, 0)]), b=road([(120, 0), (120, 60), (120, 120)]), c=road([(125, -4), (200, -60)]))
        C.fit(streets, {}, FLAT)
        self.assertEqual(([120, 0], [120, 0]), (list(streets["a"]["points"][-1]), list(streets["b"]["points"][0])))

    def test_a_side_road_follows(self):
        streets = dict(a=road([(0, 0), (100, 0), (200, 0), (200, 100), (200, 200)]), b=road([(196, 0), (260, -60), (320, -120)]))
        C.fit(streets, {}, FLAT)
        end = streets["b"]["points"][0]
        self.assertLess(C.along([tuple(p) for p in streets["a"]["points"]], end)[0], 1.)

    def test_water_and_other_roads_are_kept_clear(self):
        corner = [(0, 0), (100, 0), (200, 0), (200, 100), (200, 200)]
        dry = lambda x, y: 10. if x > 198 or y < 2 else -5.  # water inside the corner
        self.assertEqual([], C.fit(dict(a=road(corner)), {}, dry))
        beside = [(0, 16), (100, 16), (184, 16), (184, 100), (184, 200)]  # another road just inside it
        done = C.fit(dict(a=road(corner), b=road(beside, done=True)), {}, FLAT)
        self.assertEqual([], [d for d in done if d[5] > 12])


class Forks(unittest.TestCase):
    def test_slip_lanes_are_round(self):
        import pe_interchange as I
        lines = dict(through=dict(profile="twin", points=[[-500, 0], [500, 0]]), stem=dict(profile="twin", points=[[0, 500], [0, 0]]))
        ramps = I.fork(dict(form="fork", name="f", stem="stem", through="through"), lines)
        self.assertEqual(2, len(ramps))
        self.assertGreater(min(C.tightest(I.path(r)) for r in ramps.values()), 40)


class Joints(unittest.TestCase):
    def test_a_road_that_comes_at_a_slant_swings_into_the_side(self):
        import pe_highway as H
        main = H.Line("a", dict(profile="twin", points=[[-300, 0], [300, 0]]), lambda x, y: -20.)
        main.z = [10.]*len(main.s)
        for more in ({}, dict(heights=[14., 12., 10.])):
            row = H.snapped(dict(profile="road", points=[[-160, 160], [-80, 80], [0, 0]], to="a", **more), {"a": main}, True)
            pts = [tuple(p) for p in row["points"]]
            self.assertAlmostEqual(12.5, pts[-1][1], 3)
            self.assertGreater(C.tightest(pts, 6.), 25)
            self.assertLess(abs(pts[-1][0]-pts[-2][0]), .75*abs(pts[-1][1]-pts[-2][1]))  # no more than about 30 degrees from square
            self.assertEqual([-160, 160], row["points"][0])
            if more:
                self.assertEqual(len(row["points"]), len(row["heights"]))


class Wetland(unittest.TestCase):
    def test_a_tree_moves_out_of_the_road_space(self):
        import pe_wetland_clear as W
        rows = [("hw", "highway", 0., y*6., 10., 12.5, False, (0., 1.)) for y in range(-60, 61)]
        zones = W.Zones(rows)
        self.assertTrue(W.breaks(zones, 25., 0., 10., 30., 4.))
        self.assertFalse(W.breaks(zones, 60., 0., 10., 30., 4.))
        x, y, _ = W.aside(25., 0., 10., zones, FLAT, [(25., 0.)])
        self.assertFalse(W.breaks(zones, x, y, 10., 55., W.CROWN))
        self.assertLess(hypot(x-25, y), 120)


if __name__ == "__main__":
    unittest.main()
