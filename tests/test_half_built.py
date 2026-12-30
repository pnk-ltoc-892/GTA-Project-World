import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools/city-rules"), str(ROOT/"tools")]
import half_built as half  # noqa: E402


class Breaks(unittest.TestCase):
    def test_runs(self):
        self.assertEqual(half.runs([1, 0, 0, 1, 0], [6]*5), [(1, 2)])  # a single place of 6 is no break
        self.assertEqual(half.runs([0, 0], [6, 6]), [(0, 1)])

    def test_strip(self):
        row = [(o, "dirt" if abs(o) <= 4 else "grass") for o in range(-20, 21, 2)]
        self.assertEqual(half.strip(row), {"dirt"})
        self.assertEqual(half.strip([(o, "grass") for o in range(-20, 21, 2)]), set())

    def test_slot(self):
        free = {o: -4 <= o <= 14 for o in range(-24, 25, 2)}
        self.assertEqual(half.middle(free), (5., 18))  # its middle, not the map's line

    def test_beside_one_edge(self):
        at, wide = half.middle({o: o >= -4 for o in range(-24, 25, 2)})
        self.assertEqual((at, wide), (5., None))

    def test_no_room(self):
        self.assertEqual(half.middle({o: o in (0, 2) for o in range(-24, 25, 2)}), (None, None))
        self.assertEqual(half.middle({0: False}), (None, None))

    def test_even(self):
        self.assertEqual(half.even([3, 3, 3]), [3, 3, 3])
        smooth = half.even([0, 0, 8, 0, 0])
        self.assertLess(max(smooth), 4)


if __name__ == "__main__":
    unittest.main()
