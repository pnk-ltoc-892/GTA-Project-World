"""New highways end where an original road begins, and two models side by side are one road's end."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools")]
import pe_original_ends as ends  # noqa: E402


def line(**more):
    return dict(profile="road", points=[[0., 0.], [200., 0.], [400., 0.]], heights=[10., 12., 14.], to=14., tail=[1., 0.], **more)


class Shortened(unittest.TestCase):
    def test_end_moves_back_to_where_the_original_begins(self):
        l = line()
        cut = ends.shortened(l, lambda x, y: [13.] if x > 280 else [])
        self.assertEqual({"to"}, set(cut))
        self.assertAlmostEqual(280, l["points"][-1][0], delta=8)
        self.assertAlmostEqual(12.8, l["heights"][-1], delta=.15)
        self.assertNotIn("to", l)  # the real height and direction are read from the original afterwards
        self.assertNotIn("tail", l)

    def test_a_line_that_stands_already_is_reported(self):
        self.assertIsNone(ends.shortened(line(), lambda x, y: [12.]))

    def test_an_end_on_another_new_road_stays(self):
        l = dict(line(), to="hw9")
        self.assertEqual({}, ends.shortened(l, lambda x, y: [13.] if x > 280 else []))

    def test_a_road_far_below_does_not_count(self):
        self.assertEqual({}, ends.shortened(line(), lambda x, y: [2.]))


class Joined(unittest.TestCase):
    end = dict(at=[0., 0.], wide=10., z=[5., 5.], way=(1., 0.), texture="a", place=1)

    def test_side_by_side_ends_are_one(self):
        one, = ends.joined([self.end, dict(self.end, at=[.2, 10.])])
        self.assertAlmostEqual(20., one["wide"])
        self.assertAlmostEqual(5., one["at"][1])

    def test_apart_or_at_another_height_they_stay_two(self):
        self.assertEqual(2, len(ends.joined([self.end, dict(self.end, at=[0., 30.])])))
        self.assertEqual(2, len(ends.joined([self.end, dict(self.end, at=[0., 10.], z=[7., 7.])])))


if __name__ == "__main__":
    unittest.main()
