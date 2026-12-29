"""Joins of a new region: original road ends, links between streets and raised roads, double streets, open blocks, junctions."""
from math import hypot, pi
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules"), str(ROOT/"tools/road-survey")]
import pe_original_ends as ends  # noqa: E402
import pe_raised_links as links  # noqa: E402
from pe_street_things import junction_rows  # noqa: E402
from plan_to_build import filled  # noqa: E402
from single_streets import single  # noqa: E402


def slab(x0, y0, x1, y1, z=5., name="road"):
    a, b, c, d = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
    return [((a, b, c), name, 0), ((a, c, d), name, 0)]


def street(*points, z=5., kind="street"):
    return dict(type=kind, points=[list(p) for p in points], heights=[z]*len(points))


class OriginalEnds(unittest.TestCase):
    def test_end_is_found_and_side_is_not(self):
        road = [f for k in range(4) for f in slab(-5, -40+k*10, 5, -30+k*10)]  # comes from the south and stops at y 0
        rims = ends.rims(road, (0, -1))
        whole = [r for r in rims if ends.whole(r, road)]
        self.assertEqual(1, len(whole))
        self.assertAlmostEqual(0, whole[0]["at"][1])
        self.assertAlmostEqual(10, whole[0]["wide"])
        past = slab(-5, -40, 5, 0)+slab(-60, 0, 60, 10)  # runs into a cross road: no end there
        self.assertFalse([r for r in ends.rims(past, (0, -1)) if ends.whole(r, past) and abs(r["at"][1]) < 1 and r["wide"] < 20])

    def test_two_carriageways_are_one_end(self):
        row = lambda x: dict(at=[x, 0.], way=(0, -1), wide=10., z=[5., 5.], far=1.)
        both = ends.pair([row(-11), row(11)])
        self.assertAlmostEqual(0, both["at"][0])
        self.assertAlmostEqual(16, both["half"])
        self.assertIsNone(ends.pair([row(0), row(60)]))

    def test_line_starts_square_on_the_end(self):
        line = dict(profile="twin", points=[[0, -30], [0, -10], [0, 20], [0, 60], [0, 200]], heights=[9., 9., 9., 9., 9.])
        ends.moved(line, 0, dict(at=[1., 0.], way=(0, -1), z=[5., 5.], half=16., wide=32.))
        self.assertEqual([1., 0.], line["points"][0])
        self.assertEqual([1., 16.], line["points"][1])
        self.assertEqual([0, 60], line["points"][2])
        self.assertEqual((5., 16.), (line["from"], line["half_from"]))
        self.assertEqual(len(line["points"]), len(line["heights"]))


class Links(unittest.TestCase):
    def test_street_stops_short_of_a_highway_and_gets_a_link(self):
        streets = {"a": street((0, 200), (0, 100), (0, 10))}
        raised = {"hw": dict(profile="twin", points=[[-300, 0], [300, 0]], heights=[6., 6.], **{"from": 6., "to": 6.})}
        done, left = links.connect(streets, raised)
        link = next(l for n, l in raised.items() if n.startswith("link-"))
        self.assertEqual("hw", link["from"])
        self.assertEqual(link["points"][-1], streets["a"]["points"][-1])
        self.assertGreater(streets["a"]["points"][-1][1], 12.5+links.RUN-1)
        self.assertFalse([t for t in left if t.startswith("a at")])
        again = links.connect(streets, raised)[0]
        self.assertFalse([t for t in again if "linked" in t])

    def test_highway_ends_on_a_street_over_a_stub(self):
        streets = {"a": street((-100, 0), (0, 0), (100, 0))}
        raised = {"hw": dict(profile="twin", points=[[0, 300], [0, 150], [0, 0]], heights=[5., 5., 5.], **{"from": 5.})}
        links.connect(streets, raised)
        stub = streets["stub-hw-to"]
        self.assertGreaterEqual(hypot(*raised["hw"]["points"][-1]), links.STUB)
        self.assertEqual(5., raised["hw"]["half_to"])
        self.assertAlmostEqual(0, hypot(*stub["points"][0]))

    def test_stub_climbs_out_of_a_cutting(self):
        streets = {"a": street((-100, 0), (0, 0), (100, 0))}
        raised = {"hw": dict(profile="twin", points=[[0, 400], [0, 200], [0, 0]], heights=[12., 12., 12.], **{"from": 12.})}
        links.connect(streets, raised, ground=lambda x, y: 9.)
        self.assertGreaterEqual(raised["hw"]["to"], 9.)
        run = hypot(*raised["hw"]["points"][-1])
        self.assertLessEqual((raised["hw"]["to"]-5)/run, links.STUB_GRADE+.005)

    def test_street_reaches_a_standing_road(self):
        streets, raised = {"a": street((0, 0), (100, 0))}, {}
        done, left = links.connect(streets, raised, old=lambda x, y, z: (20, (120., 0.), 5.5, [1, 0]) if x > 50 else None)
        self.assertEqual([120., 0.], raised["old-a-b"]["points"][-1])
        self.assertEqual(1, len(left))

    def test_lift_fades_out(self):
        row = street((0, 0), (50, 0), (300, 0))
        links.lift(row, 0, 2.)
        self.assertEqual([7., 5., 5.], row["heights"])


class DoubleStreets(unittest.TestCase):
    def test_two_rows_become_one_and_side_streets_reach_it(self):
        lines = {"n1": street((0, 18), (100, 18)), "n2": street((100, 18), (200, 18)), "s0": street((-150, 0), (0, 0)), "s1": street((0, 0), (100, 0)), "s2": street((100, 0), (200, 0)), "s3": street((200, 0), (400, 0)),
                 "r0": street((0, 0), (0, 18)), "r1": street((100, 0), (100, 18)), "r2": street((200, 0), (200, 18)), "up": street((100, 18), (100, 200)), "down": street((100, 0), (100, -200))}
        gone = {m for m, _ in single(lines)}
        self.assertEqual({"n1", "n2", "r0", "r1", "r2"}, gone)
        self.assertEqual([100, 0], [round(v) for v in lines["up"]["points"][0]])
        self.assertEqual([100, 0], lines["down"]["points"][0])

    def test_a_street_going_on_as_another_is_no_double(self):
        lines = {"a": street((0, 0), (100, 0)), "b": street((100, 0), (140, 0)), "c": street((140, 0), (300, 0))}
        self.assertFalse(single(lines))


class Blocks(unittest.TestCase):
    def test_open_blocks_among_built_ones_are_filled(self):
        box = lambda i, j: [(i*100, j*100), (i*100+80, j*100), (i*100+80, j*100+80), (i*100, j*100+80)]
        plots = [box(i, j) for i in range(4) for j in range(3)]
        built, lost = {"homes": [0, 2, 3, 5]}, [n for n in range(12) if n not in (0, 2, 3, 5)]
        spots = [((40, 40), "homes")]
        found, land = filled(plots, built, lost, {"homes": "homes"}, spots)
        self.assertIn(1, found["homes"])  # between two built ones
        self.assertIn(11, land["homes"])  # at the far corner
        self.assertEqual(12, sum(map(len, found.values()))+sum(map(len, land.values())))

    def test_junction_arms(self):
        rows = junction_rows({"a": street((0, 0), (100, 0)), "b": street((0, 0), (0, 100)), "c": street((0, 0), (-100, 0)), "d": street((100, 0), (200, 0))})
        self.assertEqual([3], [r["arms"] for r in rows])
        self.assertTrue(any(abs(a-pi/2) < .01 for a, _ in rows[0]["ways"]))


if __name__ == "__main__":
    unittest.main()
