"""Tools that prepare a region from its plan: larger blocks, bridge ends, low bridges, roads under a standing bridge, traffic joins."""
from math import hypot
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules"), str(ROOT/"tools/road-survey")]
import merge_blocks as blocks  # noqa: E402
import open_ends  # noqa: E402
import pe_highway as highway  # noqa: E402
import pe_raised_links as links  # noqa: E402


def street(*points, z=5., kind="street"):
    return dict(type=kind, points=[list(map(float, p)) for p in points], heights=[z]*len(points))


def grid(nx, ny, step):
    """Streets of a town of nx by ny square blocks."""
    out = {}
    for i in range(nx+1):
        for j in range(ny+1):
            if i < nx:
                out[f"E{i}-{j}"] = street((i*step, j*step), ((i+1)*step, j*step))
            if j < ny:
                out[f"N{i}-{j}"] = street((i*step, j*step), (i*step, (j+1)*step))
    return out


class Blocks(unittest.TestCase):
    def test_small_blocks_become_large_enough_and_nothing_is_cut_off(self):
        town = grid(6, 4, 60.)
        places = {(i*60., j*60.) for i in range(7) for j in range(5)}
        gone = blocks.merge(town)
        self.assertTrue(gone)
        sizes = [blocks.size(r) for r, _ in blocks.Net(town).faces()]
        self.assertGreater(min(sizes), blocks.LOW)
        self.assertLessEqual(max(sizes), blocks.HIGH)
        ends = [tuple(l["points"][e]) for l in town.values() for e in (0, -1)]
        self.assertTrue(all(ends.count(p) != 1 for p in places))  # no dead end
        reached = {ends[0]}
        for _ in town:
            reached |= {tuple(l["points"][-1-e]) for l in town.values() for e in (0, -1) if tuple(l["points"][e]) in reached}
        self.assertEqual(set(ends), reached)

    def test_large_blocks_country_roads_and_links_stay(self):
        self.assertFalse(blocks.merge(grid(3, 3, 110.)))
        roads = {n: dict(l, type="road") for n, l in grid(3, 3, 60.).items()}
        self.assertFalse(blocks.merge(roads))
        two = {n: l for n, l in grid(2, 1, 60.).items()}
        self.assertEqual(["N1-0"], blocks.merge(dict(two)))
        self.assertFalse(blocks.merge(dict(two), fixed=[(60., 0.)]))  # a highway link starts there


class Ends(unittest.TestCase):
    def test_loose_end_goes_on_to_the_road_ahead(self):
        town = {"A": street((0, 0), (0, 200)), "C": street((-150, 0), (-150, 100)), "D": street((-150, 100), (-150, 200)), "B": street((-150, 100), (-90, 100), (-40, 100))}
        done, left = open_ends.settle(town, {}, {}, {})
        self.assertTrue(any("B" in t for t in done))
        self.assertLess(min(abs(p[0]) for p in town["B"]["points"]), 1)
        self.assertEqual([[0, 0], [0, 100], [0, 200]], [[round(v) for v in p] for p in town["A"]["points"]])  # the straight gets a bend there
        self.assertEqual(3, len(town["A"]["heights"]))

    def test_nothing_is_installed_after_a_failed_check(self):
        import build_region
        need = build_region.needed_before("08c-southern-towns", "install")
        for step in ("roads: cut", "city: city check", "stage: guard"):
            self.assertIn(step, need)
        self.assertEqual([], build_region.needed_before("08c-southern-towns", "roads"))
        gone = build_region.outdated("08c-southern-towns", "roads", "cut")
        self.assertIn("roads: cut", gone)  # a step that fails when repeated does not count from before
        self.assertIn("stage: guard", gone)
        self.assertNotIn("roads: links", gone)
        self.assertNotIn("stage: guard", build_region.outdated("08c-southern-towns", "city", "houses"))  # houses do not change the ground

    def test_bridge_end_comes_up_to_the_ground_with_its_street(self):
        streets = {"S": street((-100, 0), (-50, 0), (0, 0), z=8.)}
        raised = {"b": dict(profile="road", gentle="bridge", points=[[0., 0.], [40., 0.], [80., 0.]], heights=[8., 9., 10.], **{"from": 8., "to": 10.})}
        done = links.abutments(streets, raised, lambda x, y: 12. if x < 10 else 0.)
        self.assertEqual(1, len(done))
        self.assertAlmostEqual(12.1, raised["b"]["from"])
        self.assertAlmostEqual(12.1, streets["S"]["heights"][-1])
        self.assertEqual(10., raised["b"]["to"])


    def test_highway_end_comes_up_with_its_street_but_not_out_of_a_cutting(self):
        for ground, up in ((10., 10.1), (20., 8.)):
            streets = {"S": street((-100, 0), (-50, 0), (0, 0), z=8.)}
            raised = {"h": dict(profile="twin", points=[[0., 0.], [80., 0.]], **{"from": 8., "to": 9.})}
            links.abutments(streets, raised, lambda x, y: ground if x < 20 else 0.)
            self.assertAlmostEqual(up, raised["h"]["from"])
            self.assertEqual(9., raised["h"]["to"])  # no street there

    def test_street_that_goes_on_in_a_finished_region_gets_no_link(self):
        streets = {"S": street((0, 40), (0, 80), (0, 160), z=8.)}
        raised = {"h": dict(profile="twin", points=[[-200., 0.], [200., 0.]], heights=[8., 8.], **{"from": 8., "to": 8.})}
        links.connect(streets, raised, joined=[(0, 40), (0, 160)])
        self.assertEqual(["h"], list(raised))


class Heights(unittest.TestCase):
    def line(self, under, **row):
        return highway.Line("x", dict(profile="road", points=[[0., 0.], [300., 0.]], **row), under)

    def test_low_bridge_does_not_climb_to_its_planned_deck(self):
        plan = dict(heights=[30., 30.], dry=True, grade=.09)
        hump, low = self.line(lambda x, y: 0., **plan), self.line(lambda x, y: 0., gentle="bridge", **plan)
        n = len(low.pts)
        hump.heights({0: 5., n-1: 5.})
        low.heights({0: 5., n-1: 5.})
        self.assertGreater(hump.steep, .5)
        self.assertLess(low.steep, .095)

    def test_road_passes_under_a_standing_bridge(self):
        under = lambda x, y: 25. if 140 < x < 160 else 2.
        over, below = self.line(under, dry=True), self.line(under, dry=True, below=[[150, 0, 30]])
        n = len(below.pts)
        over.heights({0: 5., n-1: 5.})
        below.heights({0: 5., n-1: 5.})
        self.assertGreater(max(over.z), 25)
        self.assertLess(max(below.z), 8)


class Traffic(unittest.TestCase):
    def test_no_constant_is_set_twice(self):
        """A second constant of the same name silently changes the first: it once broke the traffic of every region."""
        import ast
        from collections import Counter
        for path in [*(ROOT/"tools").glob("pe_*.py"), *(ROOT/"tools/city-rules").glob("*.py")]:
            uses = lambda node, name: any(isinstance(v, ast.Name) and v.id == name for v in ast.walk(node.value))  # such as K = [f(k) for k in K]
            names = Counter(t.id for node in ast.parse(path.read_text("utf-8-sig")).body if isinstance(node, ast.Assign)
                            for g in node.targets for t in (g.elts if isinstance(g, ast.Tuple) else [g]) if isinstance(t, ast.Name) and t.id.isupper() and not uses(node, t.id))
            self.assertFalse([n for n, k in names.items() if k > 1], path.name)


if __name__ == "__main__":
    unittest.main()
