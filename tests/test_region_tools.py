"""The tools that plan and build whole regions: no-object zones, road joins, doubled streets, planned heights, settings files."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules")]

import pe_clear_zones as Z
import pe_highway as H
import pe_road_mesh as M
import pe_road_net as N
import pe_road_transitions as T
import pe_settings

TYPES = json.loads((ROOT/"config/road_types.json").read_text("utf-8"))
TYPES = TYPES.get("types", TYPES)


def net(lines, heights=None):
    """A network from {name: (type, points)}, through the same steps as a new area."""
    area = dict(box=[0, 0, 1, 1], kinds={}, merge=22, spacing=26, transitions=True,
                add={n: dict(type=t, points=p, **({"heights": heights[n]} if heights else {})) for n, (t, p) in lines.items()})
    made = N.Net(area, {})
    made.side_joins()
    made.merge(22)
    made.unzip()
    made.cross()
    made.merge(22)
    made.unzip()
    made.finish(TYPES)
    return made


def meshed(made, **more):
    return M.meshed(made, TYPES, lambda x, y: 10., change=True, **more)


class Zones(unittest.TestCase):
    def setUp(self):
        #           name, road, x, y, height, half width, raised, direction
        self.zones = Z.Zones([("hw", "highway", 0., k*5., 10., 12.5, False, (0., 1.)) for k in range(-20, 21)]+[("deck", "highway", 500., k*5., 30., 12.5, True, (0., 1.)) for k in range(-20, 21)])

    def test_trees_stay_far_from_a_highway(self):
        self.assertIsNotNone(self.zones.why(12.5+8, 0., 10., "tree"))
        self.assertIsNone(self.zones.why(12.5+40, 0., 10., "tree"))

    def test_lamps_may_stand_at_the_edge(self):
        self.assertIsNone(self.zones.why(12.5+1, 0., 10., "lamp"))

    def test_nothing_tall_below_a_bridge(self):
        self.assertIsNotNone(self.zones.why(500., 0., 10., "bush", tall=25.))

    def test_nothing_on_the_ground_of_an_interchange(self):
        zones = Z.Zones([], stars=[[(0, 0), (100, 0), (100, 100), (0, 100)]])
        self.assertIsNotNone(zones.why(50, 50, 0., "bush"))
        self.assertIsNone(zones.why(150, 50, 0., "bush"))


class Streets(unittest.TestCase):
    def test_a_street_drawn_twice_becomes_one(self):
        made = net({"a": ("street", [(0, 0), (100, 0), (200, 0)]), "b": ("street", [(0, 18), (100, 18), (200, 18)]), "c": ("street", [(0, 0), (0, 18)]), "d": ("street", [(200, 0), (200, 18)]),
                    "e": ("street", [(0, 18), (0, 150)]), "f": ("street", [(200, 0), (200, -150)])})
        self.assertEqual(len(made.edges), 3)
        mesh = meshed(made)
        self.assertFalse(mesh.twice or mesh.failed)
        self.assertLess(max(abs(v) for f in mesh.faces for p in f["p"] for v in p[:2]), 400)  # no corner far away

    def test_two_streets_that_cross_get_a_junction(self):
        made = net({"a": ("street", [(-100, 0), (0, 0), (100, 0)]), "b": ("street", [(0, -100), (0, 5), (0, 100)])})
        self.assertEqual(len(made.edges), 4)
        self.assertIn(4, [len(v) for v in made.arms().values()])
        self.assertFalse(M.buried(meshed(made).faces, meshed(made).rim))

    def test_a_road_on_top_of_another_gives_way(self):
        made = net({"a": ("street", [(-200, 0), (200, 0)]), "b": ("street", [(-120, 14), (120, 12)])})
        mesh = meshed(made)
        self.assertFalse(M.buried(mesh.faces, mesh.rim))

    def test_planned_heights_are_kept(self):
        """Once a switch that skips the heights turned itself on, and every road came out at height 0."""
        made = net({"a": ("road", [(0, 0), (100, 0), (200, 0)])}, {"a": [20., 22., 24.]})
        mesh = meshed(made)
        edge = made.edges["a"]
        self.assertAlmostEqual(edge["z"][len(edge["z"])//2], 22., delta=1.)
        self.assertGreater(min(p[2] for f in mesh.faces for p in f["p"]), 17.)

    def test_heights_follow_a_line_that_is_split(self):
        rows = N.part([(0., 10.), (.5, 20.), (1., 10.)], .25, .75)
        self.assertEqual([round(v, 2) for v in rows[0]], [0., 15.])
        self.assertEqual([round(v, 2) for v in rows[1]], [.5, 20.])
        self.assertEqual([round(v, 2) for v in rows[-1]], [1., 15.])

    def test_width_changes_gradually(self):
        made = net({"a": ("street", [(0, 0), (150, 0)]), "b": ("track", [(150, 0), (300, 0)])})
        reach = [v[1] for v in T.taper(made, TYPES).values()]
        self.assertGreaterEqual(sum(reach), 12)


class Raised(unittest.TestCase):
    def test_planned_heights_are_the_least(self):
        line = H.Line("x", dict(profile="lane", points=[[0, 0], [100, 0], [200, 0]], heights=[10., 16., 10.]), lambda x, y: 5.)
        line.heights({})
        self.assertGreaterEqual(line.z[len(line.z)//2], 15.7)
        self.assertLessEqual(line.steep, H.PROFILES["lane"]["grade"]+.001)


class Settings(unittest.TestCase):
    def test_each_region_has_its_own_file(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"config/region_settings").mkdir(parents=True)
            (root/"config/highways.json").write_text('{"old": {"lines": {}}}', "utf-8")
            own = root/"config/region_settings/new.json"
            own.write_text('{"highways": {"new-highways": {"lines": {"a": 1}}}}', "utf-8")
            self.assertEqual(set(pe_settings.settings(root, "highways")), {"old", "new-highways"})
            self.assertEqual(pe_settings.save(root, "highways", "new-highways", {"lines": {}}), own)
            self.assertEqual(pe_settings.settings(root, "highways")["new-highways"], {"lines": {}})
            own.write_text('{"highways": {"old": {}}}', "utf-8")
            with self.assertRaises(ValueError):
                pe_settings.settings(root, "highways")

    def test_model_numbers_of_regions_never_meet(self):
        spans = []
        for path in (ROOT/"config/region_settings").glob("*.json"):
            own = json.loads(path.read_text("utf-8"))
            spans += [v["model_ids"] for part in ("road_areas", "highways", "region_builds") for v in own.get(part, {}).values()]
        spans.sort()
        self.assertTrue(all(a[1] < b[0] for a, b in zip(spans, spans[1:])))


class PlantPlaces(unittest.TestCase):
    """Plants of a new region ask the no-object zones; finished regions are planned as before."""

    def planner(self, zone):
        import pe_neighbourhood_plan as N
        p = object.__new__(N.Planner)
        p.models = {"1": dict(name="tree_big", low=[-4, -4, 0], high=[4, 4, 12])}
        p.zones = zone
        return p

    def test_trees_stay_away_from_a_highway(self):
        from pe_clear_zones import Zones, along
        rows = [("hw", "highway", x, y, 0., 12.5, False, (u, v)) for x, y, _, u, v in along([(0, 0), (200, 0)])]
        p = self.planner(Zones(rows))
        self.assertFalse(p.allowed(1, 100, 12.5+19, 0.))
        self.assertTrue(p.allowed(1, 100, 12.5+27, 0.))

    def test_a_region_without_the_setting_is_not_changed(self):
        import pe_neighbourhood_plan as N
        self.assertIsNone(N.zones(()))
        self.assertTrue(self.planner(None).allowed(1, 0, 0, 0.))

    def test_no_roads_yet_stops_the_planning(self):
        import pe_neighbourhood_plan as N
        with self.assertRaises(SystemExit):
            N.zones(["no-such-area"])


class JoinHeights(unittest.TestCase):
    """The point added where one highway joins another gets a height of its own."""

    def test_heights_and_points_stay_equal_in_number(self):
        import pe_highway as H
        main = H.Line("a", dict(profile="twin", points=[[0, 0], [300, 0]]), lambda x, y: 0.)
        main.heights({0: 8., -1: 8.})
        for key, points in (("from", [[150, 20], [150, 32], [150, 44], [150, 90], [150, 200]]), ("to", [[150, 200], [150, 90], [150, 44], [150, 32], [150, 20]])):
            row = H.snapped({"profile": "road", "points": points, "heights": [8., 8., 9., 9., 9.], key: "a"}, {"a": main})
            self.assertEqual(len(row["points"]), len(row["heights"]))
            line = H.Line("b", row, lambda x, y: 0.)
            line.heights({0: 8.} if key == "from" else {-1: 8.})
            ys = [p[1] for p in line.pts]
            self.assertEqual(ys, sorted(ys, reverse=key == "to"))


class TrafficAreas(unittest.TestCase):
    def test_a_planned_region_gets_no_traffic_before_it_stands(self):
        import json
        from tempfile import TemporaryDirectory
        from pe_settings import traffic_areas
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"config/region_settings").mkdir(parents=True)
            (root/"config/paths.json").write_text(json.dumps(dict(areas=[dict(area="old")])))
            (root/"config/region_settings/new.json").write_text(json.dumps(dict(paths=dict(areas=[dict(area="new")]))))
            self.assertEqual(["old"], [r["area"] for r in traffic_areas(root)])
            self.assertEqual(["old", "new"], [r["area"] for r in traffic_areas(root, "new")])  # tried before it is installed
            (root/"analysis/regions/new").mkdir(parents=True)
            (root/"analysis/regions/new/installed.json").write_text("{}")
            self.assertEqual(["old", "new"], [r["area"] for r in traffic_areas(root)])


class PauseAfterAStep(unittest.TestCase):
    def test_until(self):
        from build_region import up_to
        rows = [["a", 1], ["b", 2], ["c", 3]]
        self.assertEqual(rows, up_to(rows, None))
        self.assertEqual(rows[:2], up_to(rows, "b"))
        with self.assertRaises(SystemExit):
            up_to(rows, "d")


if __name__ == "__main__":
    unittest.main()
