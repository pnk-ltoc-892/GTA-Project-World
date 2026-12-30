from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))

import pe_latest_map as latest
import pe_map_build as build
import pe_map_classify as classify
import pe_map_page as page
import complete
import pe_map_server as server
import pe_map_tiles as tiles


class NameTests(unittest.TestCase):
    def test_page_holds_every_city_name_once(self):
        self.assertNotIn("/*NAMES*/", page.PAGE)
        names = [n["name"] for n in page.NAMES]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue({"Left city", "Lake town", "Los Santos"} <= set(names))
        self.assertTrue(all(n["built"] or n["box"][0] < n["at"][0] < n["box"][2] for n in page.NAMES))


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.one = server.open_server(18765)
        self.addCleanup(self.one.server_close)

    def test_busy_port_moves_on_and_stays_local(self):
        two = server.open_server(self.one.server_address[1])
        self.addCleanup(two.server_close)
        self.assertNotEqual(self.one.server_address[1], two.server_address[1])
        self.assertEqual(two.server_address[0], "127.0.0.1")

    def test_serves_page_and_refuses_other_sites_and_files(self):
        Thread(target=self.one.serve_forever, daemon=True).start()
        self.addCleanup(self.one.shutdown)
        port = self.one.server_address[1]

        def ask(path, method="GET", body=None, **headers):
            c = HTTPConnection("127.0.0.1", port, timeout=5)
            c.request(method, path, body=body, headers=headers)
            r = c.getresponse()
            r.read()
            c.close()
            return r.status
        self.assertEqual(ask("/"), 200)
        self.assertEqual(ask("/", Host="example.com"), 403)
        self.assertEqual(ask("/refresh", "POST", Origin="http://example.com"), 403)
        self.assertEqual(ask("/tiles/latest/../../../game.json"), 404)
        self.assertEqual(ask("/state.json"), 404)
        self.assertEqual(ask("/choice", "POST", Origin="http://example.com"), 403)
        self.assertEqual(ask("/choice", "POST", body='{"9999": "keep"}'), 400)


class LineTests(unittest.TestCase):
    def test_simplify_keeps_corners(self):
        self.assertEqual(build.simplify([(0, 0), (50, .5), (100, 0), (100, 100)], 2), [(0, 0), (100, 0), (100, 100)])

    def test_gap_is_joined_only_straight_ahead(self):
        part = lambda *p: ["road", list(p), [dict(x=p[0][0], y=p[0][1], dx=1, dy=0)]]
        straight = [part((0, 0), (100, 0)), part((140, 0), (240, 0))]
        side = [part((0, 0), (100, 0)), part((120, 30), (120, 130))]
        self.assertEqual(len(build.join_gaps(straight)), 1)
        self.assertEqual(len(build.join_gaps(side)), 2)

    def test_ids_do_not_depend_on_direction(self):
        p = [(0, 0), (60, 5), (120, 0)]
        self.assertEqual(build.ident("rail", p, set()), build.ident("rail", p[::-1], set()))

    def test_half_size_picture(self):
        rgb = bytes([10, 20, 30]*2+[30, 40, 50]*2)
        self.assertEqual(tiles.half(rgb, 2), bytes([20, 30, 40]))


def road(*p, kind="road", width=12):
    ss = [dict(x=x, y=y, dx=dx, dy=dy, kind=kind, width=width) for x, y, dx, dy in build.walk(p)]
    return ["road", list(p), ss]


class TypeTests(unittest.TestCase):
    nowhere = staticmethod(lambda x, y: False)

    def types(self, *parts):
        return classify.classify(list(parts), self.nowhere)[0]

    def test_long_highway_stays_and_lone_piece_becomes_a_road(self):
        self.assertEqual(self.types(road((90000, 0), (96000, 0), kind="highway")), ["highway"])
        self.assertEqual(self.types(road((90000, 0), (90600, 0), kind="highway")), ["outer road"])

    def test_gap_between_highways_becomes_highway(self):
        parts = road((90000, 0), (93000, 0), kind="highway"), road((93000, 0), (93300, 0)), road((93300, 0), (97000, 0), kind="highway")
        self.assertEqual(self.types(*parts), ["highway"]*3)

    def test_facing_rail_ends_get_a_tunnel(self):
        a, b, away = road((90000, 0), (90500, 0)), road((91000, 0), (91500, 0)), road((90500, 900), (90500, 1500))
        for q in (a, b, away):
            q[0] = "rail"
        found = build.rail_tunnels([a, b, away], build.Near(30))
        self.assertEqual([(round(p[0][0]), round(p[-1][0])) for _, p, _ in found], [(90500, 91000)])

    def test_runway_traced_as_a_loop_is_straight(self):
        there = [dict(x=x, y=0) for x in range(0, 400, 10)]
        back = [dict(x=x, y=16) for x in range(390, -10, -10)]
        self.assertTrue(classify.straight(there+back))
        self.assertFalse(classify.straight([dict(x=x, y=x*x/400) for x in range(0, 400, 10)]))

    def test_every_shade_of_trail_is_brown_and_grass_is_not(self):
        import trace_map as trace
        for c in ((106, 105, 82), (90, 85, 49), (112, 72, 16)):
            self.assertTrue(trace.wood(c) or trace.olive(c) or trace.dusk(c), c)
        for c in ((57, 105, 45), (120, 138, 57), (246, 229, 216), (0, 0, 0)):
            self.assertFalse(trace.wood(c) or trace.olive(c) or trace.dusk(c), c)

    def test_page_and_picture_know_the_types_in_order(self):
        """Lines are drawn by number, so another order would show roads as railways."""
        self.assertEqual(len(build.TYPES), len(latest.KINDS))
        self.assertEqual((build.TYPES.index("rail"), build.TYPES.index("off-road track")), (latest.KINDS.index("rail"), latest.KINDS.index("track")))
        self.assertIn('k<3?"big":k===5?"track":k===6?"rail":"road"', page.PAGE)


class CompleteTests(unittest.TestCase):
    """A flat road 10 wide; pieces are (t0, z0, t1, z1, texture, placement, facing up)."""
    road = (-5, 0, 5, 0, "road", 1, True)
    kind = staticmethod(lambda t: "road" if t == "road" else "natural")

    def sides(self, *more):
        pieces = sorted([self.road, *more])
        return [s[0] for s in complete.look(pieces, 0, self.kind, lambda t: False)[1]]

    def test_ground_wall_and_open_edge(self):
        ground = (5, 0, 60, 2, "grass", 2, True)
        parapet = (-5.1, -1, -5, 1, "wall", 3, False)
        self.assertEqual(self.sides(ground), ["bare", "ground"])
        self.assertEqual(self.sides(ground, parapet), ["closed", "ground"])

    def test_slit_reports_its_width(self):
        far = (9, 0, 60, 0, "grass", 2, True)
        right = complete.look([self.road, far], 0, self.kind, lambda t: False)[1][1]
        self.assertEqual((right[0], right[4]), ("bare", 4))


if __name__ == "__main__":
    unittest.main()
