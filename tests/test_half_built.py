import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools/city-rules"), str(ROOT/"tools")]
import half_built as half  # noqa: E402


class Breaks(unittest.TestCase):
    def test_no_road_on_a_river_bed(self):
        cut = lambda *heights: dict(verdict="cut", why="", name="fix", leads=[], line=dict(heights=list(heights), points=[]))
        self.assertEqual("by hand", half.dry(cut(2.8, -1.8, -5.8, 1.2))["verdict"])
        self.assertNotIn("name", half.dry(cut(2.8, -1.8, -5.8, 1.2)))
        self.assertEqual("cut", half.dry(cut(4., 3., 2.5))["verdict"])
        self.assertEqual("raised", half.dry(dict(verdict="raised"))["verdict"])

    def test_a_joint_is_no_gap(self):
        gap = lambda length, rise: dict(verdict="raised", why="", name="fix", line={"points": [[0, 0], [length, 0]], "from": 9., "to": 9.+rise})
        self.assertEqual("stands", half.joint(gap(6, 0))["verdict"])
        self.assertNotIn("line", half.joint(gap(6, 0)))
        self.assertEqual("raised", half.joint(gap(60, 0))["verdict"])
        self.assertEqual("raised", half.joint(gap(6, 2))["verdict"])
        self.assertEqual("steep", half.joint(dict(verdict="steep"))["verdict"])

    def test_nothing_in_a_removed_region(self):
        row = dict(verdict="cut", why="", at=[100, 0], name="fix", leads=[], line={})
        self.assertEqual("nowhere", half.kept(row, lambda x, y: x > 50)["verdict"])
        self.assertNotIn("name", half.kept(row, lambda x, y: x > 50))
        self.assertEqual(row, half.kept(row, lambda x, y: x > 500))

    def test_a_new_road_of_ours_is_something_to_join(self):
        ours = [dict(points=[[0, 0], [100, 0]], heights=[5., 9.]), dict(points=[[300, 0], [400, 0]])]  # the second has no heights yet
        self.assertEqual(([100., 0.], 9.), half.end_of_ours(ours, 110, 5, 9))
        self.assertIsNone(half.end_of_ours(ours, 110, 5, 30))  # far above it
        self.assertIsNone(half.end_of_ours(ours, 50, 0, 7))  # beside its middle
        self.assertIsNone(half.end_of_ours(ours, 300, 0, 7))
        self.assertIsNone(half.end_of_ours([], 0, 0, 0))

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
