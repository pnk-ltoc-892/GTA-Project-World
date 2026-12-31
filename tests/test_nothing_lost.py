import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools/city-rules"), str(ROOT/"tools")]
import nothing_lost as lost  # noqa: E402

LINE = [(0, 0, 5), (100, 0, 5)]


def road(state="missing", **k):
    return dict(dict(id="CR-ABCDE", kind="street", state=state, points=LINE, length=100.), **k)


def judge(r, built=None, half=None, verdict=None, trimmed=(), share=0.):
    return lost.road(r, built or {}, half or {}, verdict or {}, trimmed, lambda r: share)[0]


class Roads(unittest.TestCase):
    def test_built(self):
        self.assertEqual(judge(road(), {"CR-ABCDE-1": [(500, 0), (600, 0)]}), "built")
        self.assertEqual(judge(road(), {"other": [(-20, 8), (120, 8)]}), "built")

    def test_lost(self):
        self.assertEqual(judge(road(), {"CR-ABCDX": [(500, 0), (600, 0)]}), "lost")
        self.assertEqual(judge(road(), verdict={"CR-ABCDE": ["build", ""]}), "lost")

    def test_reasons(self):
        self.assertEqual(judge(road(), verdict={"CR-ABCDE": ["leave out", "climbs"]}), "reason")
        self.assertEqual(judge(road(), trimmed={"CR-ABCDE"}), "reason")
        self.assertEqual(judge(road(), share=.8), "reason")
        self.assertEqual(judge(road(kind="rail")), "reason")

    def test_half_built(self):
        cut = dict(verdict="cut", why="", name="fix-cr-abcde-1", at=[50, 0], long=40)
        self.assertEqual(judge(road(), {"fix-cr-abcde-1": [(30, 0), (70, 0)]}, {"CR-ABCDE": [cut]}), "built")
        self.assertEqual(judge(road(), {}, {"CR-ABCDE": [cut]}), "lost")
        self.assertEqual(judge(road(), {}, {"CR-ABCDE": [dict(cut, verdict="stands")]}), "reason")
        self.assertEqual(judge(road(), {}, {"CR-ABCDE": [dict(cut, verdict="by hand")]}), "lost")


class Rest(unittest.TestCase):
    def test_services(self):
        rows = lost.services(["bank", "gym", "gym", "church"], ["gym", "bank"], {"church": "why"})
        self.assertEqual(sorted(r[:2] for r in rows), [("built", "bank"), ("built", "gym"), ("lost", "gym"), ("reason", "church")])

    def test_blocks(self):
        ring = [(0, 0), (10, 0), (10, 10), (0, 10)]
        city = dict(plots=[ring], lots=[dict(plot=0)], grounds={})
        self.assertEqual(lost.block(dict(ring=ring), city, "houses")[0], "built")
        self.assertEqual(lost.block(dict(ring=ring), dict(city, lots=[]), "houses")[0], "lost")
        self.assertEqual(lost.block(dict(ring=ring), dict(city, lots=[]), "join with its neighbour")[0], "reason")

    def test_only_roads_of_this_part_count(self):
        region = lambda x, y: 7 if x > 500 else 1
        self.assertIsNone(lost.elsewhere(LINE, 4200, region, {7}))
        self.assertIsNone(lost.elsewhere(LINE, None, region, {7}))
        self.assertIn("north", lost.elsewhere([(0, 4300, 5), (100, 4300, 5)], 4200, region, set()))
        self.assertIn("removed", lost.elsewhere([(600, 0, 5), (700, 0, 5)], 4200, region, {7}))

    def test_package(self):
        spots = lost.placed(["inst", "123, house, 0, 1.000000, 2.000000, 3.000000, 0, 0, 0, 1, -1", "end"])
        self.assertEqual(lost.absent([dict(model=123, at=[1, 2, 3])], spots), [])
        self.assertEqual(len(lost.absent([dict(model=123, at=[1, 2.4, 3]), dict(model=124, at=[1, 2, 3])], spots)), 2)


if __name__ == "__main__":
    unittest.main()
