"""Roads stay near the ground they cross (tools/city-rules/near_ground.py)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules")]
import near_ground as tool  # noqa: E402


def road(points, heights, kind="road"):
    return dict(type=kind, points=[list(p) for p in points], heights=list(heights))


class Near(unittest.TestCase):
    def hill(self, x, y):
        return 10.+max(0., 12.-abs(x-300)*.08)  # a hill 12 high, sides of 8%

    def test_road_goes_over_a_hill_instead_of_through_it(self):
        town = {"A": road([(0, 0), (300, 0), (600, 0)], [10, 10, 10])}
        before = tool.near(town, self.hill)
        self.assertEqual("A", before[0][0])
        l = town["A"]
        self.assertEqual((10, 10), (l["heights"][0], l["heights"][-1]))
        for (p, z), (q, y) in zip(zip(l["points"], l["heights"]), list(zip(l["points"], l["heights"]))[1:]):
            self.assertLess(abs(self.hill(*p)-z), tool.DEEP+.6)
            self.assertLess(abs(y-z), .096*abs(q[0]-p[0])+.02)

    def test_road_on_the_ground_stays_as_planned(self):
        town = {"A": road([(0, 0), (100, 0)], [10, 10])}
        self.assertEqual([], tool.near(town, lambda x, y: 11.))
        self.assertEqual([[0, 0], [100, 0]], town["A"]["points"])

    def test_junction_moves_with_all_its_roads_unless_something_holds_it(self):
        def town():
            return {"A": road([(0, 0), (100, 0)], [10, 10]), "B": road([(105, 0), (200, 0)], [10.5, 10])}
        ground = lambda x, y: 20. if 60 < x < 140 else 10.
        free = town()
        tool.junctions(free, ground, [])
        self.assertGreater(free["A"]["heights"][-1], 16)
        self.assertAlmostEqual(.5, free["B"]["heights"][0]-free["A"]["heights"][-1])  # both ends move alike
        held = town()
        self.assertFalse([r for r in tool.junctions(held, ground, [(110, 10)]) if 60 < r[0][0] < 140])
        self.assertEqual(10, held["A"]["heights"][-1])

    def test_thin_piece_at_a_bend_in_height_is_turned(self):
        import pe_road_cut as cutter
        points = [(0., 0., 0.), (5., -.01, .3), (10., 0., 0.), (5., 8., 0.)]  # three corners on the road's edge, one in the field
        area = lambda t: sum(points[t[i]][0]*points[t[i-2]][1]-points[t[i-2]][0]*points[t[i]][1] for i in range(3))/2
        rows = [(0, 1, 2), (0, 2, 3)]
        for before in ({7: list(rows)}, {7: rows[:1], 8: rows[1:]}):  # in one ground triangle, and in two neighbours
            now = {n: list(v) for n, v in before.items()}
            self.assertEqual(1, cutter.turned(now, points))
            new = [t for v in now.values() for t in v]
            self.assertEqual({(0, 1, 3), (1, 2, 3)}, {tuple(sorted(t)) for t in new})
            self.assertAlmostEqual(sum(map(area, rows)), sum(map(area, new)))
            self.assertTrue(all(area(t) > 0 for t in new))  # still facing up
        apart = {7: rows[:1], 8: rows[1:]}
        self.assertEqual(0, cutter.turned(apart, points, lambda m, n: False))  # grass and sand keep their border
        points[1] = (5., -.01, .02)
        self.assertEqual(0, cutter.turned({7: list(rows)}, points))  # no bend, nothing to do


if __name__ == "__main__":
    unittest.main()
