"""Parked cars of the new towns: pe_parked.py."""
from math import pi
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey"), str(ROOT/"tools/city-rules")]
import pe_parked as C  # noqa: E402
from pe_open_blocks import rules  # noqa: E402

BAYS = dict(texture=rules()["bays"][0][0], ring=[[0, 0], [64, 0], [64, 5.6], [0, 5.6]], frame=[0, 0, 0, 6.4, 5.6])


def town(**more):
    return dict(dict(grounds={"3": dict(kind="car park", shapes=[BAYS])}, lots=[], objects=[]), **more)


class Cars(unittest.TestCase):
    def test_some_bays_are_taken_and_every_car_stands_in_one(self):
        spots = C.spots(town())
        self.assertTrue(2 < len(spots) < 15)
        for x, y, way, model in spots:
            self.assertAlmostEqual(0, (x/C.BAY-.5) % 1 % 1, places=6) if (x/C.BAY-.5) % 1 < .5 else self.assertAlmostEqual(1, (x/C.BAY-.5) % 1, places=6)
            self.assertAlmostEqual(2.8, y)
            self.assertIn(round(abs(way), 5), (round(pi/2, 5),))
            self.assertEqual(-1, model)

    def test_no_car_without_ground_or_on_a_thing(self):
        self.assertEqual([], C.rows(town(), lambda x, y: None))
        lamp = [dict(at=[x, 2.8, 0], quad=None, part_of=None) for x in range(0, 66, 2)]
        self.assertEqual([], C.rows(town(objects=lamp), lambda x, y: (5., "plot")))

    def test_a_row_has_the_form_of_the_game(self):
        for r in C.rows(town(), lambda x, y: (5., "plot")):
            v = [float(q) for q in r.split(",")]
            self.assertEqual(12, len(v))
            self.assertAlmostEqual(5.6, v[2])
            self.assertLessEqual(abs(v[3]), pi+.001)


if __name__ == "__main__":
    unittest.main()
