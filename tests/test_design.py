"""The design of regions still to build, and the rules that came with it."""
from math import cos, pi, sin
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey")]
import pe_design as design  # noqa: E402
import pe_house_plots as hp  # noqa: E402
import split_region as split  # noqa: E402


class Design(unittest.TestCase):
    def test_turn_is_read_from_the_rotation(self):
        for degrees in (0, 90, 200, 359):
            half = degrees*pi/360
            self.assertAlmostEqual(degrees, design.turn((0, 0, sin(half), cos(half))), 1)

    def test_every_type_gets_a_sort_the_viewer_can_draw(self):
        rows = [("building", "house1"), ("plant", "elmtreegrn_hi"), ("plant", "sm_des_bush1"), ("street object", "streetlamp1"), ("street object", "trafficlight1"), ("fence or wall", "fence4"), ("roof part", "aircon")]
        self.assertEqual([0, 1, 2, 3, 4, 5, 6], [design.sort_of(dict(type=t, name=n)) for t, n in rows])
        self.assertEqual(7, len(design.SORTS))


class Hills(unittest.TestCase):
    def plot(self, wide):
        lot = dict(front=[0., 0.], out=0., pad=[-wide/2, wide/2, .2, 13.], rect=[-wide/2-1, wide/2+1, 0., 14.], top=[0., 0., 10.], house=[-wide/2, wide/2, 1., 13.])
        return hp.Plot(lot)

    def test_a_hilly_city_may_have_higher_walls_but_not_at_a_small_house_front(self):
        behind = lambda x, y: 10. if x > -7 else 8.3  # the land drops 1.7 behind the house
        self.assertIsNotNone(hp.steep(self.plot(20), behind))
        self.assertIsNone(hp.steep(self.plot(20), behind, 2.2))
        front = lambda x, y: 9.3 if x > -.5 else 10.  # the street lies .7 lower
        self.assertIsNotNone(hp.steep(self.plot(20), front, 2.2))
        self.assertIsNone(hp.steep(self.plot(60), front, 2.2))
        self.assertIsNotNone(hp.steep(self.plot(60), front))


class Part(unittest.TestCase):
    def test_a_number_means_south_of_it(self):
        inside = split.part("4200")
        self.assertTrue(inside(0, 4100))
        self.assertFalse(inside(0, 4300))

    def test_regions_of_the_viewer_can_be_taken_out(self):
        import pe_map_regions as regions
        town = next(r for r in regions.regions() if r["id"] == 21)
        self.assertTrue(split.part("in:21")(*town["at"]))
        self.assertFalse(split.part("in:20")(*town["at"]))


if __name__ == "__main__":
    unittest.main()
