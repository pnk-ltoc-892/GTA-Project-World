"""A raised road that meets a street's end at a sharp angle bends into it."""
from math import hypot
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]

import pe_raised_links as R


class Swing(unittest.TestCase):
    def meet(self, way):
        streets = dict(a=dict(type="street", points=[[0, 0], [way[0]*50, way[1]*50], [way[0]*100, way[1]*100]], heights=[10., 11., 12.]))
        raised = {"link": dict(profile="road", points=[[-60, 0], [0, 0]], **{"from": 14., "to": 10.})}
        return streets, raised, R.swing(streets, raised)

    def test_a_square_meeting_becomes_a_bend(self):
        streets, raised, (done, left) = self.meet((0, 1))
        self.assertEqual((1, 0), (len(done), len(left)))
        self.assertEqual([0, 24], [round(v) for v in streets["a"]["points"][0]])
        self.assertEqual(streets["a"]["points"][0], raised["link"]["points"][-1])
        self.assertAlmostEqual(raised["link"]["to"], streets["a"]["heights"][0], 2)
        self.assertEqual([0, 1], raised["link"]["tail"])
        self.assertLess(max(hypot(x, y) for x, y in raised["link"]["points"][2:-1]), 26)
        self.assertEqual(([], []), R.swing(streets, raised))  # a second run changes nothing

    def test_a_straight_meeting_stays(self):
        streets, raised, (done, left) = self.meet((1, 0))
        self.assertEqual(([], [], [[-60, 0], [0, 0]]), (done, left, raised["link"]["points"]))


if __name__ == "__main__":
    unittest.main()
