import sys
import unittest
from math import hypot
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
import pe_draped_tracks as laid  # noqa: E402
from collections import defaultdict  # noqa: E402


def ground(*rows):
    g = laid.Ground.__new__(laid.Ground)
    g.cells, g.trunks = defaultdict(list), []
    for t, kind in rows:
        g.put(t, kind)
    return g


def hill(x, y):
    return 10+.1*x+.05*y


def square(x0, y0, x1, y1, kind, lift=0.):
    a, b, c, d = ((x, y, hill(x, y)+lift) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)))
    return ((a, b, c), kind), ((a, c, d), kind)


class Tracks(unittest.TestCase):
    def test_lies_on_the_ground(self):
        faces, middle = laid.drape([(5, 20), (75, 20)], 11., ground(*square(0, 0, 80, 40, "land")), 10.)
        area = sum(((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2 for a, b, c in (f["p"] for f in faces))
        self.assertAlmostEqual(area, 70*2*laid.HALF, delta=6)
        for f in faces:
            for x, y, z in f["p"]:
                self.assertAlmostEqual(z-hill(x, y), laid.OVER, delta=.02)
        self.assertGreater(len(middle), 8)

    def test_stops_at_a_road(self):
        faces, _ = laid.drape([(5, 20), (75, 20)], 11., ground(*square(0, 0, 40, 40, "land"), *square(40, 0, 80, 40, "road")), 10.)
        self.assertLessEqual(max(p[0] for f in faces for p in f["p"]), 40.01)

    def test_only_the_top_ground_carries_it(self):
        one, _ = laid.drape([(5, 20), (75, 20)], 11., ground(*square(0, 0, 80, 40, "land")), 10.)
        two, _ = laid.drape([(5, 20), (75, 20)], 11., ground(*square(0, 0, 80, 40, "land"), *square(0, 0, 80, 40, "land", -1.)), 10.)
        self.assertEqual(len(one), len(two))

    def test_goes_round_a_tree(self):
        line = laid.round_trees([(float(x), 0.) for x in range(0, 61, 6)], [(30., 1.)])
        self.assertGreater(min(hypot(x-30, y-1) for x, y in line), laid.TREE-1.)
        self.assertEqual((line[0], line[-1]), ((0., 0.), (60., 0.)))


class WayRound(unittest.TestCase):
    line = [(0., 0.), (200., 0.)]

    def test_goes_round_a_mound(self):
        mound = lambda x, y: max(0., 20-hypot(x-100, y)*.6)
        way = laid.way_round(self.line, mound)
        self.assertEqual((self.line[0], self.line[-1]), (way[0], way[-1]))
        self.assertTrue(max(abs(p[1]) for p in way) > 12)
        self.assertTrue(all(abs(mound(*b)-mound(*a))/hypot(b[0]-a[0], b[1]-a[1]) <= .42 for a, b in zip(way, way[1:]) if a != b))

    def test_no_way_over_a_cliff(self):
        self.assertIsNone(laid.way_round(self.line, lambda x, y: 0. if x < 100 else 30.))

    def test_keeps_off_what_is_in_the_way(self):
        way = laid.way_round(self.line, lambda x, y: None if abs(x-100) < 12 and y < 30 else 0.)
        self.assertTrue(all(not (abs(x-100) < 12 and y < 30) for x, y in way))

if __name__ == "__main__":
    unittest.main()
