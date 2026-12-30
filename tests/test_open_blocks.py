"""Parks, squares and car parks on empty blocks: pe_open_blocks.py, and the ground they are drawn on."""
from math import cos, hypot, pi, sin
from pathlib import Path
from random import Random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey"), str(ROOT/"tools/city-rules")]
import pe_open_blocks as O  # noqa: E402
from city import inside  # noqa: E402

LOOK = dict(path="way", paving="stone", concrete="plain", grass="lawn", bays="bays", asphalt="tar")


def block(wide, deep, turn=.3):
    return [(500+x*cos(turn)-y*sin(turn), 300+x*sin(turn)+y*cos(turn)) for x, y in ((-wide/2, -deep/2), (wide/2, -deep/2), (wide/2, deep/2), (-wide/2, deep/2))]


def land(**more):
    return dict(dict(town=False, busy=False, at=(0, 0), land=5000, grade=0., far=0., beside="homes"), **more)


class Choice(unittest.TestCase):
    def town(self, n=40):
        return {100+i: land(town=True, busy=True, at=(i*50, 0)) for i in range(n)}

    def test_each_kind_in_proportion(self):
        free = {i: land(at=(i*400, 900), beside=("shops", "homes")[i % 2]) for i in range(20)}
        kinds = list(O.choose({**self.town(), **free}, O.rules()).values())
        self.assertEqual((2, 2, 3), tuple(kinds.count(k) for k in ("car park", "square", "park")))

    def test_steep_far_small_and_used_blocks_stay_out(self):
        bad = {1: land(grade=.3), 2: land(far=500), 3: land(land=300), 4: land(town=True, busy=True)}
        self.assertEqual({}, O.choose({**self.town(), **bad}, O.rules()))

    def test_empty_land_goes_before_a_block_for_houses(self):
        rows = {**self.town(10), 1: land(town=True, beside="homes"), 2: land(beside="homes", grade=.1)}
        self.assertEqual("park", O.choose(rows, O.rules())[2])

    def test_a_village_needs_none(self):
        self.assertEqual({}, O.choose({**self.town(5), 1: land()}, O.rules()))


class Slopes(unittest.TestCase):
    ring = block(120, 90)
    street = staticmethod(lambda x, y: None if inside(x, y, block(120, 90)) else (10., "street"))

    @staticmethod
    def hill(x, y):
        return 10+max(0., 45-hypot(x-500, y-300))*.36

    def test_only_a_steep_block_becomes_a_slope_park(self):
        book = O.rules()["slope park"]
        self.assertTrue(O.is_steep(self.ring, self.hill, book))
        self.assertFalse(O.is_steep(self.ring, lambda x, y: 10+.02*x, book))

    def test_the_walk_leads_from_the_street_to_the_top(self):
        (x, y), ways = O.climb(lambda x, y: inside(x, y, self.ring), self.hill, self.street, self.ring)
        self.assertLess(hypot(x-500, y-300), 6)
        self.assertEqual(2, len(ways))
        for line in ways:
            self.assertIsNotNone(self.street(*line[0]))
            self.assertLess(hypot(line[-1][0]-x, line[-1][1]-y), .1)
            for a, b in zip(line, line[1:]):
                self.assertLess(abs(self.hill(*a)-self.hill(*b)), .5*hypot(a[0]-b[0], a[1]-b[1])+.01)

    def test_without_free_land_there_is_no_walk(self):
        self.assertIsNone(O.climb(lambda x, y: False, self.hill, self.street, self.ring))

    def test_its_shapes_are_convex_and_anticlockwise(self):
        walk = O.climb(lambda x, y: inside(x, y, self.ring), self.hill, self.street, self.ring)
        shapes, things = O.slope_park(walk, LOOK, self.hill)
        self.assertGreater(len(things), 4)
        for s in shapes:
            r = s["ring"]
            for a, b, c in zip(r, r[1:]+r[:1], r[2:]+r[:2]):
                self.assertGreater((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]), 0)

    def test_a_house_up_the_slope_is_found(self):
        from pe_house_plots import Plot
        lot = lambda top: Plot(dict(front=(0., 0.), out=0., pad=[-5, 5, 2, 12], top=[0, 0, top]))
        flat, street = lambda x, y: 10., lambda x, y: (10., "street") if x > 0 else None
        self.assertAlmostEqual(0, O.rise(lot(10.), flat, street))
        self.assertAlmostEqual(4, O.rise(lot(14.), flat, street))
        self.assertIsNone(O.rise(lot(10.), flat, lambda x, y: None))


class Airfield(unittest.TestCase):
    look = dict(LOOK, runway="runway", taxi="runway", stripe="paint", apron="apron")

    def test_runway_taxiway_apron_and_hangars_lie_inside(self):
        ring = block(600, 230)
        shapes, things = O.airfield(O.Frame(ring), lambda x, y: inside(x, y, ring), self.look)
        self.assertEqual({"runway", "paint", "apron"}, {s["texture"] for s in shapes})
        self.assertTrue(all(inside(*p, ring) for s in shapes for p in s["ring"]))
        self.assertGreaterEqual(sum(t[0] == "hangar" for t in things), 2)
        self.assertGreater(max(hypot(s["ring"][0][0]-s["ring"][1][0], s["ring"][0][1]-s["ring"][1][1]) for s in shapes), 500)

    def test_hangars_look_to_the_runway(self):
        ring = block(600, 230, 0.)
        shapes, things = O.airfield(O.Frame(ring), lambda x, y: inside(x, y, ring), self.look)
        run = next(s["ring"] for s in shapes if s["texture"] == "runway")
        for _, x, y, turn in (t for t in things if t[0] == "hangar"):
            self.assertGreater((sum(p[1] for p in run)/4-y)*-cos(turn), 0)  # the front of the model is its -y side

    def test_a_small_block_gets_none(self):
        ring = block(150, 90)
        self.assertEqual(([], []), O.airfield(O.Frame(ring), lambda x, y: inside(x, y, ring), self.look))


class Drawing(unittest.TestCase):
    def test_the_frame_lies_along_the_longer_side(self):
        f = O.Frame(block(100, 40))
        self.assertAlmostEqual(100, f.wide, 3)
        self.assertAlmostEqual(40, f.deep, 3)
        self.assertAlmostEqual(12, f.local(*f.world(12, -7))[0], 6)

    def test_every_shape_is_convex_and_anticlockwise(self):
        for draw in (O.park, O.square, lambda *a: O.car_park(*a, O.rules()["bay"])):
            ring = block(120, 80)
            for s in draw(ring, O.Frame(ring), LOOK, Random(1), True)[0]:
                r = s["ring"]
                turns = [(b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]) for a, b, c in zip(r, r[1:]+r[:1], r[2:]+r[:2])]
                self.assertGreater(min(turns), 0)

    def test_things_stand_inside_their_block(self):
        for draw in (O.park, O.square, lambda *a: O.car_park(*a, O.rules()["bay"])):
            ring = block(120, 80)
            for _, x, y, _ in draw(ring, O.Frame(ring), LOOK, Random(1), True)[1]:
                self.assertTrue(inside(x, y, ring))

    def test_hoops_look_at_each_other(self):
        ring = block(130, 100)
        a, b = [t for t in O.park(ring, O.Frame(ring), LOOK, Random(1), True)[1] if t[0] == "hoop"]
        for one, two in ((a, b), (b, a)):
            w, far = one[3]-pi/2, hypot(two[1]-one[1], two[2]-one[2])  # the board looks along -y of the model
            self.assertGreater((cos(w)*(two[1]-one[1])+sin(w)*(two[2]-one[2]))/far, .99)

    def test_a_slope_gets_no_ball_court(self):
        ring = block(130, 100)
        self.assertNotIn("hoop", [t[0] for t in O.park(ring, O.Frame(ring), LOOK, Random(1), False)[1]])

    def test_bays_have_a_lane_to_drive_in(self):
        ring, bay = block(110, 60), O.rules()["bay"]
        f = O.Frame(ring)
        rows = sorted(tuple(sorted(f.local(*p)[1] for p in s["ring"]))[::3] for s in O.car_park(ring, f, LOOK, Random(1), True, bay)[0] if s["texture"] == "bays")
        gaps = [b[0]-a[1] for a, b in zip(rows, rows[1:])]
        self.assertGreaterEqual(len(rows), 4)
        self.assertTrue(all(g < .01 or g > bay["aisle"]-.01 for g in gaps))
        self.assertFalse(any(a < .01 and b < .01 for a, b in zip(gaps, gaps[1:])))  # never three rows without a lane


class Ground(unittest.TestCase):
    def test_a_path_is_cut_into_the_land_and_nothing_is_lost(self):
        import pe_yard_ground as Y
        from unittest import mock
        ring = [(0., 0., 5.), (40., 0., 5.), (40., 40., 5.), (0., 40., 5.)]
        city = dict(plots=[ring], kinds=["a"], lots=[], closed=1, grounds={"0": dict(kind="park", shapes=[dict(ring=[[-1, 18], [41, 18], [41, 22], [-1, 22]], texture="way")])})
        look = lambda *_: ("meadow", "book", 5., (1, 1, 1, 255), (1, 1, 1, 255))
        source = {"c": ({}, mock.Mock(faces=[]))}
        with mock.patch.object(Y, "used_in", lambda *_: {"way"}), mock.patch.object(Y, "filler", lambda rule, *_: (rule["yard"], *look()[1:])):
            out, faces, _ = Y.surfaces(city, {"a": dict(name="a", city="c", build=False, plot_style="s")}, source, [(0, 0, ring[:3]), (1, 0, [ring[0], ring[2], ring[3]])], {}, {}, terrain_look=look)
        land = {}
        for f in faces:
            land[f["texture"]] = land.get(f["texture"], 0)+Y.flat([p[:2] for p in f["p"]])
        self.assertAlmostEqual(160, land["way"], 3)
        self.assertAlmostEqual(1440, land["meadow"], 3)
        self.assertEqual(2, len(out))


class Even(unittest.TestCase):
    def test_every_city_has_an_even_surface_for_large_areas(self):
        from pe_yard_mix import book, even
        for name, have in book()["surfaces"].items():
            self.assertTrue(even(have["paving"]+have["concrete"]), name)
        self.assertEqual(["patio_64"], even(["patio_64", "pave02_128"]))


class Holder(unittest.TestCase):
    def test_ground_takes_its_texture_from_a_file_that_holds_it(self):
        from collections import Counter
        from pe_yard_ground import holder
        held = {"parentless": set(), "own": {"stone"}}
        self.assertEqual("own", holder("Stone", Counter({"parentless": 9, "own": 2}), held.get))
        self.assertEqual("parentless", holder("sand", Counter({"parentless": 9, "own": 2}), held.get))


class Services(unittest.TestCase):
    def test_a_large_city_gets_a_mall_and_a_planned_stadium(self):
        town = lambda n: dict(areas=[dict(name="x", plots=list(range(n)))])
        self.assertEqual([], O.large(town(20)))
        self.assertEqual(["shopping mall"], [r["service"] for r in O.large(town(80))])
        self.assertEqual([[5, 6]], [r["at"] for r in O.large(town(20), [dict(type="stadium", at=[5, 6]), dict(type="airport", at=[1, 1])])])

    def test_no_bay_below_a_building(self):
        ring = block(120, 80, 0.)
        rows = O.car_park(ring, O.Frame(ring), LOOK, Random(1), True, O.rules()["bay"], lambda x, y: x > 500)[0]
        self.assertLessEqual(max(p[0] for s in rows if s["texture"] == "bays" for p in s["ring"]), 500)

    def test_another_city_follows_the_towns_own(self):
        import pe_neighbourhood_plan as N
        table = {"fire station": [["own", 1, "a"], ["far", 2, "b"]], "school": [["far", 3, "c"]]}
        settings = dict(areas=[dict(city="own", name="x")], essential=[dict(service=s, at=[0, 0], model=9) for s in table])
        self.assertEqual([[["own", 1], ["far", 2]], [["far", 3]]], [[list(c) for c in rows] for _, _, rows in N.services_of(settings, table)])
        self.assertEqual([[["own", 1]], []], [[list(c) for c in rows] for _, _, rows in N.services_of(dict(settings, own_parts=True), table)])


if __name__ == "__main__":
    unittest.main()
