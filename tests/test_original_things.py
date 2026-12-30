"""Lamps and other things along the original's own streets: pe_street_things.py."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey"), str(ROOT/"tools/city-rules")]
import pe_street_things as T  # noqa: E402


def street(x, y):
    return (10., "road") if abs(y) <= 6 else (10.1, "pave") if abs(y) <= 9 else None


class Kerbs(unittest.TestCase):
    def test_the_lanes_end_at_the_pavement(self):
        self.assertAlmostEqual(6, T.kerb(street, 0, 0, 0, 1), delta=.5)

    def test_a_square_has_no_kerb(self):
        self.assertIsNone(T.kerb(lambda x, y: (10., "road"), 0, 0, 0, 1))

    def test_beside_the_lanes_there_is_none_either(self):
        self.assertIsNone(T.kerb(street, 0, 8, 0, 1))

    def test_half_of_an_even_street(self):
        self.assertAlmostEqual(6, T.half_of(street, [(0., 0.), (60., 0.), (120., 0.)]), delta=.5)

    def test_no_street_no_width(self):
        self.assertIsNone(T.half_of(lambda x, y: None, [(0., 0.), (120., 0.)]))


if __name__ == "__main__":
    unittest.main()
