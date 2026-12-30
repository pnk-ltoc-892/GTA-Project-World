"""Communities beside country roads: pe_roadside.py, and what stands along the roads: pe_street_things.beside_roads."""
from pathlib import Path
from random import Random
from math import cos, sin
import json
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules")]
import pe_roadside as R  # noqa: E402
import pe_street_things as T  # noqa: E402

RULES = json.loads((ROOT/"config/roadside_communities.json").read_text("utf-8"))
flat = lambda x, y: 10.
free = lambda x, y: False


def road(x0, x1, y=0., z=10.):
    return [(float(x), y, z) for x in range(x0, x1+1, 20)]


class Communities(unittest.TestCase):
    def test_a_long_road_gets_a_place_every_few_stretches_and_no_two_close_together(self):
        found = R.find([road(0, 4000)], flat, free, RULES)
        self.assertGreaterEqual(len(found), 6)
        spots = sorted(r["at"][0] for r in found)
        self.assertGreaterEqual(min(b-a for a, b in zip(spots, spots[1:])), RULES["apart"]-1)

    def test_fuel_stations_keep_their_distance_and_kinds_change(self):
        found = R.find([road(0, 4000)], flat, free, RULES)
        fuel = sorted(r["at"][0] for r in found if "fuel" in r["kind"])
        self.assertTrue(fuel)
        self.assertTrue(all(b-a >= RULES["fuel_apart"]-1 for a, b in zip(fuel, fuel[1:])))
        self.assertGreaterEqual(len({r["kind"] for r in found}), 3)

    def test_a_small_station_stands_where_the_large_one_finds_no_room(self):
        bent = [(600*sin(a/60), 600-600*cos(a/60), 10.) for a in range(0, 90)]
        kinds = {r["kind"] for r in R.find([bent], flat, free, RULES)}
        self.assertIn("small fuel stop", kinds)
        self.assertNotIn("fuel stop", kinds)

    def test_a_border_with_developed_land_comes_first(self):
        found = R.find([road(0, 4000)], flat, free, RULES, border=lambda x, y: 3990-x if x > 3300 else R.FAR)
        self.assertGreater(found[0]["at"][0], 3300)
        self.assertIsNotNone(found[0]["border"])

    def test_a_beach_stop_needs_the_sea(self):
        self.assertNotIn("beach stop", {r["kind"] for r in R.find([road(0, 4000)], flat, free, RULES)})
        self.assertIn("beach stop", {r["kind"] for r in R.find([road(0, 4000)], flat, free, RULES, sea=lambda x, y: 100.)})

    def test_steep_low_or_taken_land_stays_empty(self):
        self.assertEqual([], R.find([road(0, 2000)], lambda x, y: 10+abs(y)*.6, free, RULES))
        self.assertEqual([], R.find([road(0, 2000, z=1.)], lambda x, y: 1., free, RULES))
        self.assertEqual([], R.find([road(0, 2000)], flat, lambda x, y: True, RULES))

    def test_the_main_building_needs_level_ground_at_its_front(self):
        ring = R.outline(road(0, 400), R.along(road(0, 400)), 200., 1, 85., 46.)
        self.assertTrue(R.seated(ring, flat, [18, 20]))
        self.assertFalse(R.seated(ring, lambda x, y: 10+x*.08, [18, 20]))
        self.assertTrue(R.seated(ring, lambda x, y: 10+max(0, x-190)*.2, [18, 20]), "one level spot is enough")

    def test_no_road_runs_through_a_place(self):
        side = [(1000., float(y), 10.) for y in range(-300, 301, 20)]
        rows = R.find([road(0, 2000), side], flat, free, RULES)
        self.assertTrue(rows)
        self.assertFalse(any(R.within((1000., float(y)), r["ring"]) for r in rows for y in range(-300, 301, 5)))

    def test_road_pieces_join_where_one_drives_straight_on(self):
        a, b, side = road(0, 200), road(200, 400), [(200., float(y), 10.) for y in range(0, 201, 20)]
        ways = sorted(R.along(w)[-1] for w in R.chains([(1, 2, a), (2, 3, b), (2, 4, side)]))
        self.assertEqual([200, 400], [round(w) for w in ways])
        self.assertEqual([400], [round(R.along(w)[-1]) for w in R.chains([(1, 2, a), (3, 2, b[::-1])])])

    def test_a_ring_road_is_joined_once(self):
        corner = [(0., 0., 0.), (100., 0., 0.), (100., 100., 0.), (0., 100., 0.)]
        ways = R.chains([(k, (k+1) % 4, [corner[k], corner[(k+1) % 4]]) for k in range(4)], turn=100)
        self.assertEqual([400], [round(R.along(w)[-1]) for w in ways])

    def test_large_triangles_give_the_height(self):
        land = R.Land([[(-5000, -5000, 0), (5000, -5000, 0), (0, 5000, 100)]], [(0., 0.)])
        self.assertAlmostEqual(50, land(0., 0.))
        self.assertIsNone(land(3000., 0.))

    def test_roads_cut_from_an_older_ground_are_noticed(self):
        self.assertFalse(R.outdated([(0, 0, 1)], [(0, 0, 5), (9, 9, 9)]))
        self.assertTrue(R.outdated([(0, 0, 1)], [(3, 0, 1)]))

    def test_each_place_gets_an_area_and_an_earlier_run_goes(self):
        stops = R.find([road(0, 4000)], flat, free, RULES)
        build = dict(open=[dict(ring=[], by="hand"), *(dict(r, by="roadside") for r in stops)], areas=[dict(name="town"), *R.areas(stops, RULES, 7, [])])
        self.assertEqual([[7+n] for n in range(len(stops))], [a["plots"] for a in build["areas"][1:]])
        lots = [dict(area=a["name"], model=m) for a in build["areas"][1:] for m in (a["must"][0][0], 1)]
        self.assertTrue(R.poor(build, lots)[0])
        self.assertFalse(R.poor(build, [dict(r, model=1) for r in lots])[0], "a fuel stop without its station")
        self.assertFalse(R.poor(build, [])[0])
        R.strip(build)
        self.assertEqual((1, 1), (len(build["open"]), len(build["areas"])))

    def test_all_models_of_the_settings_exist(self):
        names = {m.lower() for k in RULES["kinds"].values() for row in k["must"] for m in row}
        if (ROOT/"data/city-survey/models.json").exists():
            self.assertEqual(names, set(R.models(names)))


class Rails(unittest.TestCase):
    def test_a_railway_still_to_lay_is_kept_free(self):
        import gzip
        import pe_neighbourhood_plan as N
        plan = dict(routes=[dict(kind="rail", state="missing", points=[[0, 0, 5], [100, 0, 5]]), dict(kind="rail", state="built", points=[[0, 50, 5], [100, 50, 5]])])
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(N, "ROOT", Path(folder)):
            (Path(folder)/"data/region-plans").mkdir(parents=True)
            (Path(folder)/"data/region-plans/x.json.gz").write_bytes(gzip.compress(json.dumps(plan).encode()))
            on = N.planned_rails("x")
            self.assertIsNone(N.planned_rails("other"))
        self.assertEqual([True, True, False, False], [on(50, 0), on(50, 7), on(50, 20), on(50, 50)])


class Sound(unittest.TestCase):
    def test_a_wall_of_two_faces_back_to_back_is_closed(self):
        import pe_building_sound as S
        ring = [(0., 0.), (10., 0.), (10., 10.), (0., 10.)]
        front = [((0, 0, 0), (0, 0, 5), (0, 10, 5)), ((0, 0, 0), (0, 10, 5), (0, 10, 0))]
        back = [(a, c, b) for a, b, c in front]
        seen = [S.Side(faces, ring, 0.).hit(.4, 2.)[1] for faces in (front, back)]
        self.assertEqual({True, False}, set(seen))
        for faces in (front+back, back+front):
            self.assertTrue(S.Side(faces, ring, 0.).hit(.4, 2.)[1])


class Beside(unittest.TestCase):
    class Things:
        def __init__(self):
            self.rows, self.dice = [], Random(1)

        def beside(self, pts, s, side, half, off, kind, names, least=0):
            self.rows.append(dict(kind=kind, s=s, side=side, off=off))
            return True

    def test_poles_and_boards_line_a_road_and_lamps_only_a_community(self):
        things = self.Things()
        put = T.beside_roads(things, [("road", 5., road(0, 4000))], RULES["beside"], [(500, 40)])
        self.assertGreater(put["wire pole"], 60)
        self.assertEqual(2, put["billboard"])
        self.assertTrue(all(400 < r["s"] < 600 for r in things.rows if r["kind"] == "lamp"))
        self.assertTrue(all("fixed" in r for r in things.rows))

    def test_a_raised_road_stays_bare(self):
        self.assertEqual({}, T.beside_roads(self.Things(), [("highway", 10., road(0, 2000, z=25.))], RULES["beside"], level=flat))


class BuiltUp(unittest.TestCase):
    def test_no_country_stop_in_a_block_with_houses(self):
        from pe_roadside import built_up
        blocked = built_up(lambda x, y: x < 0, [[(10, 10), (50, 10), (50, 50), (10, 50)]])
        self.assertEqual([True, True, False], [blocked(-1, 0), blocked(30, 30), blocked(60, 30)])


if __name__ == "__main__":
    unittest.main()
