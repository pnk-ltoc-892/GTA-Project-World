"""What is measured before anything is installed: pe_look.py, pe_passes.py, seams and jogs in pe_curves.py, steps that only look."""
from pathlib import Path
from unittest import mock
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
import build_region  # noqa: E402
import pe_curves as C  # noqa: E402
import pe_look as L  # noqa: E402
import pe_passes as P  # noqa: E402

HIGHWAY = dict(profile="twin", points=[[-300, 0], [300, 0]])


def deck(z, x0=-20, x1=20, look="lane"):
    a, b, c, d = (x0, -10, z), (x1, -10, z), (x1, 10, z), (x0, 10, z)
    return [dict(p=(a, b, c), look=look), dict(p=(a, c, d), look=look)]


class Passes(unittest.TestCase):
    def test_a_highway_climbs_over_a_street_that_goes_on(self):
        found, _ = P.passes(dict(s=dict(points=[[0, -200], [0, 200]], heights=[10, 20])), dict(hw1=HIGHWAY))
        self.assertEqual({"hw1": [[[0, 0], round(15+P.ROOM, 1)]]}, found)

    def test_a_street_that_ends_at_the_highway_is_left_to_its_link(self):
        self.assertEqual({}, P.passes(dict(s=dict(points=[[0, -200], [0, 12]], heights=[10, 10])), dict(hw1=HIGHWAY))[0])

    def test_two_pieces_that_meet_below_it_count_as_going_on(self):
        rows = dict(s=dict(points=[[0, -200], [0, 12]], heights=[10, 10]), t=dict(points=[[0, 12], [0, 200]], heights=[10, 10]))
        self.assertIn("hw1", P.passes(rows, dict(hw1=HIGHWAY))[0])


class Existing(unittest.TestCase):
    ROAD = [((0, -200, 10.), (0, 200, 10.))]

    def test_a_highway_climbs_over_an_existing_road(self):
        found, _ = P.over_standing(dict(hw1=HIGHWAY), self.ROAD)
        self.assertEqual({"hw1": [[[0, 0], round(10+P.ROOM, 1)]]}, found)

    def test_a_road_that_passes_below_the_existing_one_is_left_alone(self):
        self.assertEqual({}, P.over_standing(dict(hw1=dict(HIGHWAY, heights=[2, 2])), self.ROAD)[0])

    def test_only_real_crossings_without_room_are_named(self):
        line = lambda z, x=300: dict(hw1=dict(points=[(-300, 0, z), (x, 0, z)]))
        self.assertTrue(P.tight(line(16.), self.ROAD))  # 4.5 free
        self.assertTrue(P.tight(line(10.5), self.ROAD))  # runs into it
        self.assertFalse(P.tight(line(17.5), self.ROAD))
        self.assertFalse(P.tight(line(10., 20), self.ROAD))  # ends there: a join

    def test_a_bridge_climbs_only_away_from_its_ends(self):
        streets = dict(s=dict(points=[[0, -200], [0, 200]], heights=[10, 10]))
        self.assertIn("b", P.passes(streets, dict(b=dict(profile="road", points=[[-300, 0], [300, 0]])))[0])
        self.assertEqual({}, P.passes(streets, dict(b=dict(profile="road", points=[[-300, 0], [30, 0]])))[0])


class Look(unittest.TestCase):
    def test_low_passage_is_named_and_a_high_one_is_not(self):
        street = [dict(p=((0, 0, 10.), (2, 0, 10.), (0, 2, 10.)))]
        self.assertTrue(L.low(street, deck(12.)))
        self.assertTrue(L.low(street, deck(10.5)))
        self.assertTrue(L.low(street, deck(16.5)))  # 5 free: too low for trucks under the owner's rule
        self.assertFalse(L.low(street, deck(17.2)))
        self.assertFalse(L.low(street, deck(10.)))  # the same surface: a join

    def test_two_surfaces_on_each_other_are_found(self):
        self.assertTrue(L.doubled(deck(5.)+deck(5.1), [(0, 0)]))
        self.assertFalse(L.doubled(deck(5.)+deck(12.), [(0, 0)]))
        self.assertFalse(L.doubled(deck(5., -20, 0)+deck(5., 0, 20), [(0, 0)]))

    def test_a_sharp_bend_is_named_with_its_place(self):
        line = lambda *p: dict(points=[(*q, 5.) for q in p], kind="twin")
        found = L.sharp(dict(a=line((0, 0), (100, 0), (100, 100)), b=line((0, 0), (100, 0), (200, 0))))
        self.assertEqual(["a"], [r[0] for r in found])
        self.assertLess(abs(found[0][3]-100)+abs(found[0][4]), 15)


class Curves(unittest.TestCase):
    def test_a_jog_goes_and_a_real_bend_stays(self):
        jog = dict(points=[[0, 0], [100, 0], [200, 0], [240, 15], [245, 2], [400, 0], [500, 0]], heights=[1, 2, 3, 4, 5, 6, 7])
        self.assertTrue(C.unjogged(jog))
        self.assertEqual(len(jog["points"]), len(jog["heights"]))
        self.assertTrue(all(abs(p[1]) < 3 for p in jog["points"]))
        bend = dict(points=[[0, 0], [100, 0], [200, 0], [290, 40], [350, 110], [380, 200], [380, 300]])
        self.assertEqual(0, C.unjogged(bend))

    def test_street_and_link_keep_one_height_at_their_seam(self):
        streets = dict(s=dict(type="street", points=[[0, 0], [80, 0], [160, 0], [200, 60]], heights=[10., 10., 10., 10.]))
        raised = dict(l=dict(profile="road", points=[[200, 60], [240, 160], [240, 300]], **{"from": 10., "to": 10.}))
        C.fit(streets, raised, lambda x, y: 10+y*.02)
        self.assertEqual(streets["s"]["points"][-1], raised["l"]["points"][0])
        self.assertAlmostEqual(streets["s"]["heights"][-1], raised["l"]["from"], delta=.02)


class Driver(unittest.TestCase):
    def test_a_failed_look_does_not_hide_the_next_but_blocks_the_stage(self):
        ran = []
        def step(name, good):
            return [name, lambda *_: ran.append(name) or good]
        rows = dict(roads=[step("cut", True), step("ground moved", False), step("road look", True)], city=[], stage=[step("trim", True)], check=[], install=[])
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(build_region, "ROOT", Path(folder)), mock.patch.object(build_region, "steps", lambda region: rows):
            self.assertEqual(1, build_region.run("x", "roads", True))
            self.assertEqual(["cut", "ground moved", "road look"], ran)
            self.assertNotIn("roads: ground moved", json.loads((Path(folder)/"analysis/regions/x/build.json").read_text()))
            self.assertEqual(1, build_region.run("x", "stage", True))
            self.assertNotIn("trim", ran)


class Buried(unittest.TestCase):
    def test_a_building_below_its_street_is_no_house_to_copy(self):
        from pe_neighbourhood_plan import buried
        for name, over, tall, wanted in (("house on a slope below its street", .3, 9., True), ("leg of a bridge", -.6, 75., True), ("house", 6., 7., False),
                                         ("low shed", 2.5, 2.7, False), ("tower with a deep foundation", 9., 47., False), ("trailer under its ground", -5.6, 3.3, True)):
            self.assertEqual(wanted, buried(over, tall), name)


class Boards(unittest.TestCase):
    def test_a_board_may_hang_over_a_roof_but_not_go_into_a_wall(self):
        from pe_street_things import into
        models = {"1": dict(low=[-10, -1, -12], high=[10, 1, 9]), "2": dict(low=[-5, -5, 0], high=[5, 5, 8]), "3": dict(low=[-5, -5, 0], high=[5, 5, 30])}
        board = [((-10, 0, 0), (10, 0, 0), (10, 0, 9), "board"), ((-10, 0, 0), (10, 0, 9), (-10, 0, 9), "board")]
        row = dict(model=1, name="board", at=(0, 0, 12), quat=(0, 0, 0, 1))
        house = lambda model, x: dict(model=model, name=f"m{model}", at=(x, 0, 0), quad=[(x-5, -5), (x+5, -5), (x+5, 5), (x-5, 5)])
        self.assertIsNone(into(row, [house(2, 8)], models, board))
        self.assertEqual("m3", into(row, [house(3, 8)], models, board))
        self.assertIsNone(into(row, [house(3, 40)], models, board))


class Services(unittest.TestCase):
    TABLE = {"fuel station": [["los-santos", 5, "a"], ["rose-city", 7, "b"]], "gym": [["san-fierro", 9, "c"]], "bank": [["las-venturas", 3, "d"], ["san-fierro", 4, "e"]]}

    def test_the_copied_city_serves_first_and_one_other_only_as_a_spare(self):
        from pe_neighbourhood_plan import services_of
        need = lambda s, m: dict(service=s, model=m, at=[1, 2])
        rows = services_of(dict(areas=[dict(city="los-santos")], essential=[need("fuel station", 7), need("gym", 1), need("bank", 3)]), self.TABLE)
        self.assertEqual([("los-santos", 5), ("rose-city", 7)], rows[0][2])  # its own first, the plan's Rose City model only if that fits nowhere
        own = services_of(dict(areas=[dict(city="los-santos")], own_parts=True, essential=[need("fuel station", 7)]), self.TABLE)
        self.assertEqual([("los-santos", 5)], own[0][2])  # Vice City uses its own parts only
        self.assertEqual([("san-fierro", 9)], rows[1][2])
        self.assertEqual([("san-fierro", 4), ("las-venturas", 3)], rows[2][2])  # San Fierro is asked already; the plan's own building comes last
        self.assertEqual([], services_of(dict(areas=[dict(city="los-santos")]), self.TABLE))


if __name__ == "__main__":
    unittest.main()
