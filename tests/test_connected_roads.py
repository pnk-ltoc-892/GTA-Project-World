"""No paved road ends in nowhere: finding the ends, joining them, choosing the missing roads, and their traffic."""
from math import hypot
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
import connect_ends as connect  # noqa: E402
import dead_ends  # noqa: E402
import missing_roads as missing  # noqa: E402
import pe_latest_map as latest  # noqa: E402
import pe_paths as paths  # noqa: E402
import traffic_ties as ties  # noqa: E402


def network(places, pairs):
    """Nodes and links in the form of common._network."""
    nodes = {k: ("car", *p) for k, p in places.items()}
    links = {k: [] for k in nodes}
    for a, b in pairs:
        links[a].append((b,))
        links[b].append((a,))
    return nodes, links


class DeadEnds(unittest.TestCase):
    def test_an_end_in_a_meadow_is_found_and_a_junction_is_not(self):
        places = {1: (0, 0, 5), 2: (100, 0, 5), 3: (200, 0, 5), 4: (100, 90, 5)}
        found = dead_ends.ends(*network(places, [(1, 2), (2, 3), (2, 4)]), lambda *_: True)
        self.assertEqual(sorted(r["point"] for r in found), [1, 3, 4])

    def test_a_dirt_track_may_end(self):
        places = {1: (0, 0, 5), 2: (100, 0, 5)}
        self.assertEqual(dead_ends.ends(*network(places, [(1, 2)]), lambda *_: False), [])

    def test_points_put_out_of_use_are_not_roads(self):
        places = {1: (0, 0, -300), 2: (100, 0, -300)}
        self.assertEqual(dict(dead_ends.graph(*network(places, [(1, 2)]))), {})


class Flat:
    """A world with roads as boxes on level ground: [(x0, y0, x1, y1, height)]."""
    def __init__(self, *roads, ground=0.):
        self.roads, self.level = roads, ground

    def at(self, x, y):
        return [(z, "tar", "road") for a, b, c, d, z in self.roads if a <= x <= c and b <= y <= d] or [(self.level, "grass", "natural")]

    def road(self, x, y, z, level=3.5):
        rows = [r for r in self.at(x, y) if r[2] == "road" and abs(r[0]-z) < level]
        return min(rows, key=lambda r: abs(r[0]-z))[:2] if rows else None

    def floor(self, x, y, z):
        return max(r[0] for r in self.at(x, y))

    def ground(self, x, y, z=None):
        return max(r[0] for r in self.at(x, y))

    def over(self, x, y, z):
        return set()


class Joining(unittest.TestCase):
    ends = [dict(at=[0, 0, 0], way=[1., 0.])]
    world = Flat((-80, -6, 4, 6, 0.), (60, -80, 74, 80, 1.))

    def test_a_join_begins_on_the_end_and_stops_on_the_other_road(self):
        line, note = connect.line_of(dict(name="j", a=[0, 0], b=[66, 0]), self.ends, self.world)
        (x, _), (u, _) = line["points"][0], line["points"][-1]
        self.assertTrue(2 < x < 4.1 and 60 < u < 64, (x, u))
        self.assertAlmostEqual(line["to"]-line["from"], 1, delta=.01)

    def test_a_climb_over_the_limit_is_refused(self):
        world = Flat((-80, -6, 4, 6, 0.), (60, -80, 74, 80, 12.))
        self.assertIsNone(connect.line_of(dict(name="j", a=[0, 0], b=[66, 0]), self.ends, world)[0])

    def test_a_loop_comes_back_square_into_its_own_road(self):
        one, two, into = connect.loop_of((0., 0.), (1., 0.), 0., 1, 16)
        self.assertAlmostEqual(hypot(one[-1][0]-two[0][0], one[-1][1]-two[0][1]), 0, places=6)
        self.assertAlmostEqual(two[-1][1], 0, places=6)  # on the middle of the road it left by
        self.assertAlmostEqual(into[1], -1, places=6)

    def test_joins_that_share_an_end_do_not_lie_at_one_height(self):
        rows = connect.lifted([dict(a=[0, 0], b=[50, 0]), dict(a=[90, 0], b=[52, 3]), dict(a=[500, 0], b=[600, 0])])
        self.assertEqual([r.get("lift", 0) for r in rows], [0, .05, 0])


    def test_the_real_map_draws_roads_black_and_tracks_brown(self):
        rows = connect.shapes({"paved-1": dict(points=[(0, 0, 5), (9, 0, 5)], half=4.7), "track-2": dict(points=[(0, 0, 5), (9, 0, 5)], half=3)})
        self.assertEqual([(r["kind"], r["width"], r["line"][1]) for r in rows], [("road", 9.4, [9., 0.]), ("brown", 8, [9., 0.])])


class Missing(unittest.TestCase):
    @staticmethod
    def line(i, a, b, ends=(99, 99), **more):
        return {**dict(i=i, kind="road", pts=[a, b], long=hypot(a[0]-b[0], a[1]-b[1]), on=0, hard=0, wet=0, n=9, a=ends[0], b=ends[1], steep=.05), **more}

    def test_what_leads_to_nothing_goes_with_all_that_led_to_it(self):
        rows = [self.line(1, (0, 0), (100, 0), (0, 99)), self.line(2, (100, 0), (200, 0)), self.line(3, (0, 50), (90, 50), (0, 0))]
        stay, _, _, out = missing.chosen(rows, "paved")
        self.assertEqual([r["i"] for r in stay], [3])
        self.assertEqual(set(out.values()), {"leads to nothing"})

    def test_lines_that_run_on_become_one_road_and_a_third_joins_it(self):
        rows = [self.line(1, (0, 0), (100, 0), (0, 99)), self.line(2, (200, 0), (100, 0), (0, 99)), self.line(3, (100, 90), (100, 0), (0, 99))]
        stay, ends, held, _ = missing.chosen(rows, "paved")
        roads = missing.chains(stay, ends, held)
        self.assertEqual(sorted(len(r["pts"]) for r in roads), [2, 3])
        branch = next(r for r in roads if len(r["pts"]) == 2)
        self.assertEqual((branch["pts"][-1], branch["to"]), ((100, 0), next(r["i"] for r in roads if r is not branch)))

    def test_houses_cliffs_and_water_are_reasons(self):
        why = lambda **v: missing.why_not(self.line(1, (0, 0), (100, 0), **v), "paved", lambda x, y: 99)
        self.assertEqual((why(hard=1), why(steep=.5), why(wet=8), why()), ("buildings stand there", "too steep", "over water or a hole", None))

    def test_the_map_shows_neither_railways_nor_dropped_lines_as_missing(self):
        build = [[4, "a", [(0, 0), (100, 0)], 1], [4, "b", [(0, 50), (100, 50)], 1], [6, "r", [(0, 9), (90, 9)], 1]]
        left = latest.still_wanted(build, [dict(kind="road", a=[100, 1], b=[1, 0])])
        self.assertEqual([q[1] for q in left], ["b"])


class Ties(unittest.TestCase):
    def test_a_car_is_not_sent_over_grass_or_a_step(self):
        road = lambda x, y, z: (0., "tar") if x < 40 else (3., "tar") if x > 60 else None
        self.assertEqual(ties.carried(road, (0, 0), (36, 0), 0.), 0.)
        self.assertIsNone(ties.carried(road, (0, 0), (80, 0), 0.))
        self.assertIsNone(ties.carried(lambda x, y, z: (0. if x < 40 else 3., "tar"), (0, 0), (80, 0), 0.))

    def test_a_road_is_followed_round_its_bend(self):
        middle = lambda x, y: abs(hypot(x, y-100)-100) < 6 and x >= -1  # a half circle
        got = ties.led_on(dict(at=[0, 0, 0], way=[1., 0.]), lambda x, y, z: (0., "tar") if middle(x, y) else None, 0., lambda x, y: [(100., 100., 0.)])
        self.assertIsNotNone(got)
        self.assertEqual(got[1], (100., 100., 0.))
        self.assertAlmostEqual(got[0], 157, delta=15)

    def test_the_end_of_a_new_road_takes_both_ends_of_the_road_it_meets(self):
        points = {("a", "car", 1): (0., 0., 0., True, 0), ("a", "car", 2): (60., 0., 0., True, 0), ("j", "car", "raised", "x", False, 0): (30., 8., 0., True, 0)}
        links = [(("a", "car", 1), ("a", "car", 2), 1, 1)]
        end = ("j", "car", "raised", "x", False, 0)
        _, more = paths.hooked({}, points, links, [(end, {end})], [])
        self.assertEqual({q for l in more for q in l[:2]}, set(points))

    def test_a_dirt_track_of_the_plan_has_no_traffic(self):
        self.assertEqual([paths.off_road(n) for n in ("track-544", "paved-1", "join-85")], [True, False, False])

    def test_a_tie_keeps_to_the_direction_of_a_one_way_road(self):
        points = {("a", "car", 1): (0., 0., 0., True, 0), ("a", "car", 2): (60., 0., 0., True, 0), ("b", "car", 1): (90., 0., 0., True, 0)}
        links = [(("a", "car", 1), ("a", "car", 2), 2, 0)]  # cars only arrive at 2
        _, more = paths.hooked({}, points, links, [], [dict(a=[60, 0, 0], b=[90, 0, 0])])
        self.assertEqual([l[2:] for l in more], [(1, 0)])


class Written(unittest.TestCase):
    def test_every_decision_has_its_reason(self):
        for row in json.loads((ROOT/"config/dead_ends.json").read_text("utf-8"))["purpose"]:
            self.assertTrue(row["why"] and len(row["at"]) == 2)
        names = [r["name"] for k in ("joins", "planned") for r in json.loads((ROOT/"config/connections.json").read_text("utf-8")).get(k, [])]
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
