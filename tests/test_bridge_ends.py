from math import hypot
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
import bridge_ends  # noqa: E402
import loose_ends  # noqa: E402
import pe_road_net as roads  # noqa: E402


def street(*points, z=5.):
    return dict(type="street", points=[list(p) for p in points], heights=[z]*len(points))


class Room(unittest.TestCase):
    def bridge(self):
        return dict(b=dict(profile="road", points=[[0., 0.], [50., 0.], [100., 0.]], heights=[5., 6., 5.], to=5., **{"from": 5.}))

    def test_a_short_piece_before_a_junction_is_made_longer(self):
        raised = self.bridge()
        streets = dict(stub=street((100, 0), (110, 0)), north=street((110, 0), (110, 200)), south=street((110, 0), (110, -200)), west=street((0, 0), (-90, 0)))
        done = bridge_ends.room(streets, raised, lambda x, y: 4.)
        self.assertEqual(1, len(done))
        self.assertAlmostEqual(26., hypot(*(a-b for a, b in zip(*streets["stub"]["points"]))), 1)
        self.assertEqual(raised["b"]["points"][-1], streets["stub"]["points"][0])
        self.assertEqual(raised["b"]["to"], streets["stub"]["heights"][0])
        self.assertEqual([0., 0.], raised["b"]["points"][0])  # the other end has a long street

    def test_the_bridge_stays_long_where_the_ground_falls_away(self):
        raised, streets = self.bridge(), dict(stub=street((100, 0), (110, 0)), north=street((110, 0), (110, 200)), west=street((0, 0), (-90, 0)))
        done = bridge_ends.room(streets, raised, lambda x, y: -6.)
        self.assertTrue(done[0].startswith("TIGHT"))
        self.assertEqual([100., 0.], raised["b"]["points"][-1])

    def test_a_missing_piece_is_added(self):
        raised, streets = self.bridge(), dict(across=street((135, -200), (135, 200)), west=street((0, 0), (-90, 0)))
        bridge_ends.room(streets, raised, lambda x, y: 4.)
        self.assertEqual([[100., 0.], [135., 0.]], streets["end-b-to"]["points"])


class Loose(unittest.TestCase):
    def setUp(self):
        self.lines = dict(b=dict(kind="road", points=[(0., 0., 5.), (100., 0., 5.)], dirs=[(1., 0.)]*2, halves=[5., 5.]))

    def names(self, streets, original=lambda x, y: ()):
        return [r[:2] for r in loose_ends.loose(self.lines, streets, original)]

    def test_gaps_and_steps_are_found(self):
        west = [(0., 0., 5.), (-6., 0., 5.)]
        self.assertEqual([], self.names([*west, (100., 0., 5.2)]))
        self.assertEqual([("b", "to")], self.names(west))  # nothing there
        self.assertEqual([("b", "to")], self.names([*west, (100., 0., 2.7), (106., 0., 5.)]))  # a wall of 2.3
        self.assertEqual([("b", "to")], self.names([*west, (133., 0., 5.)]))  # 33 away
        self.assertEqual([], self.names(west, lambda x, y: (5.1,) if x > 100 else ()))  # an original road goes on
        self.assertEqual([("b", "to")], self.names(west, lambda x, y: (13.9,) if x > 114 else ()))


class Held(unittest.TestCase):
    def test_a_street_at_a_bridge_survives_the_merging_of_junctions(self):
        for ends, left in (((), 2), ([(0., 0., 5.)], 3)):
            net = roads.Net(dict(box=[0, 0, 1, 1], kinds={}, add=dict(stub=street((0, 0), (18, 0)), north=street((18, 0), (18, 200)), south=street((18, 0), (18, -200)))), {})
            net.hold(ends)
            net.merge(22)
            self.assertEqual(left, len(net.edges))


class Dropped(unittest.TestCase):
    def test_a_connection_that_was_left_out_is_reported(self):
        lines = {"hw1": dict(points=[(0, 0, 5), (100, 0, 5)]), "hw2": dict(points=[(0, 50, 5), (100, 50, 5)])}
        planned = {"end-hw1-to": {}, "stub-hw2-from": {}}
        self.assertEqual([("hw1", "to", (100, 0), 20.)], loose_ends.dropped(lines, planned, [(120, 0, 5), (0, 50, 5)]))
        self.assertEqual([], loose_ends.dropped(lines, planned, [(100, 1, 5), (0, 50, 5)]))
        self.assertEqual([], loose_ends.dropped(lines, {}, []))

    def test_a_part_knows_the_plan_it_was_taken_from(self):
        self.assertEqual("07-basin-port-shore", loose_ends.whole_of("07a-basin-town"))
        self.assertIsNone(loose_ends.whole_of("04-argal-town"))


if __name__ == "__main__":
    unittest.main()
