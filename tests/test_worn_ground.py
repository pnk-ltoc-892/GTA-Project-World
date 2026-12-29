"""A region built after another on the same ground plan starts from the ground the first one left."""
import pickle
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools")]
import pe_road_cut as cut  # noqa: E402


class Worn(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        points = [(x*10., y*10., 0., "land") for y in range(2) for x in range(4)]
        faces = [t for x in range(3) for t in ((x, x+1, x+4), (x+1, x+5, x+4))]
        self.plan = dict(points=points, triangles=faces, weights=[{"grass": 1.}]*8, cover=["grass"]*6, stacks=[("grass",)]*6, order=("grass",), owners={})
        (self.root/"analysis/regions/hill").mkdir(parents=True)
        (self.root/"analysis/regions/hill/plan.pickle").write_bytes(pickle.dumps(self.plan))
        self.area = dict(plan="hill")

    def first(self):
        """Region one takes triangle 0 for a road, splits triangle 1, raises point 7 and covers triangle 5 with a yard."""
        new = dict(self.plan, points=[*self.plan["points"][:7], (30., 10., 2., "land"), (5., 5., 0., "road")], weights=[*self.plan["weights"], {}])
        (self.root/"analysis/regions/one").mkdir(exist_ok=True)
        with mock.patch.object(cut, "home_tiles", lambda *_: [0, 0, 0, 1, 1, 1]):
            return cut.wear(self.root, "one", "one-city", self.area, self.plan, new, {0: [], 1: [(1, 5, 8)], 4: [4], 5: [5]}, {(5, 5)})

    def test_later_region_sees_roads_yards_and_moved_points(self):
        self.first()
        plan = cut.ground_parts(self.root, dict(self.area, worn={"hill": "one"}))[0]["plan"]
        shapes = [tuple(plan["points"][i][:3] for i in t) for t in plan["triangles"]]
        self.assertEqual(4, len(shapes))  # one under the road and one under the yard are gone
        self.assertIn(((10., 0., 0.), (10., 10., 0.), (5., 5., 0.)), shapes)
        self.assertEqual([0, 0, 1, 1], plan["home"])  # every piece keeps its tile
        self.assertEqual(6, len(cut.ground_parts(self.root, self.area)[0]["plan"]["triangles"]))  # older regions still find the ground they were cut from

    def test_only_the_last_installed_region_counts(self):
        self.first()
        (self.root/"analysis/regions/two").mkdir()
        state = dict(cut.worn_ground(self.root, "one"), city="two-city", history={"hill": ["one", "two"]})
        (self.root/"analysis/regions/two/ground.pickle").write_bytes(pickle.dumps(state))
        rows = {n: dict(plan="hill") for n in ("one", "two", "three")}
        def worn(name, *built):
            parent = mock.Mock()
            parent.manifest = dict(coverage=dict(regions=dict(built=dict.fromkeys(built))))
            with mock.patch("pe_settings.settings", lambda *_: rows), mock.patch.object(cut.tiles_in, "parent_of", lambda _: ({}, parent)):
                return cut.worn_by(self.root, name, self.area)
        self.assertEqual({"hill": "two"}, worn("three", "one", "one-city", "two", "two-city"))
        self.assertEqual({"hill": "one"}, worn("two", "one", "one-city"))
        self.assertEqual({}, worn("one", "one", "one-city", "two", "two-city"))  # never from itself
        with self.assertRaises(SystemExit):
            worn("three", "one")  # its yards are not in yet


if __name__ == "__main__":
    unittest.main()
