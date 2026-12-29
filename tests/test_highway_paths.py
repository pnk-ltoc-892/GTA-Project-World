from math import hypot
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey")]
import pe_highway_paths as highway  # noqa: E402
import pe_paths as paths  # noqa: E402


def line(kind, points, half):
    dirs = []
    for k in range(len(points)):
        a, b = points[max(0, k-1)], points[min(len(points)-1, k+1)]
        d = hypot(b[0]-a[0], b[1]-a[1])
        dirs.append(((b[0]-a[0])/d, (b[1]-a[1])/d))
    return dict(kind=kind, points=[(*p, 5.) for p in points], dirs=dirs, half=half, halves=[half]*len(points))


class HighwayPaths(unittest.TestCase):
    def network(self, ramp, **more):
        lines = {"main": line("twin", [(x, 0) for x in range(0, 601, 6)], 12.5), "off": line("ramp", ramp, 4.), "up": line("twin", [(300, y) for y in range(-300, 301, 6)], 12.5)}
        rows = {"main": {}, "up": {}, "off": dict(beside_from="main", beside_to="up")}
        old = {(1, n): (*p, 5., True) for n, p in enumerate(((-9, -8), (-9, 8), (609, -8), (609, 8), (292, -309), (308, -309), (292, 309), (308, 309)))}
        return highway.network(lines, rows, {}, old)

    def test_drives_on_the_right_and_ramps_follow_the_traffic(self):
        # from the south side of a road to the east (driven eastwards) to the west side of one to the north (driven southwards)
        points, links = self.network([(200-0, -16), (230, -18), (260, -40), (282, -80), (284, -120)])
        way = {k: [q for q in links if k in q[:2]] for k in points}
        east = [k for k in points if k[2:4] == ("main", False)]
        self.assertTrue(all(points[k][1] == -7.5 for k in east))
        ramp = [k for k in points if k[2] == "off"]
        self.assertGreater(points[ramp[-1]][0], points[ramp[0]][0])  # leaves eastwards
        self.assertTrue(any(a[2:4] == ("main", False) and b == ramp[0] and (x, y) == (1, 0) for a, b, x, y in way[ramp[0]]))
        self.assertTrue(any(a == ramp[-1] and b[2:4] == ("up", True) and (x, y) == (1, 0) for a, b, x, y in way[ramp[-1]]))
        self.assertEqual(sum(isinstance(a[0], int) or isinstance(b[0], int) for a, b, *_ in links), 8)

    def test_a_ramp_that_ends_square_turns_both_ways(self):
        lines = {"up": line("twin", [(x, 0) for x in range(-300, 301, 6)], 12.5), "low": line("twin", [(0, y) for y in range(-300, 301, 6)], 12.5)}
        rows = {"up": {}, "low": {}}
        for n, x, y in (("off", -1, -1), ("on", 1, -1)):  # both south of the upper road, where it is driven eastwards
            lines[n], rows[n] = line("ramp", [(x*k, y*18) for k in range(130, 12, -6)]+[(x*12.5, y*18)], 4.), dict(beside_from="up", to="low")
        old = {(1, n): (*p, 5., True) for n, p in enumerate(((-309, -8), (-309, 8), (309, -8), (309, 8), (-8, -309), (8, -309), (-8, 309), (8, 309)))}
        points, links = highway.network(lines, rows, {}, old)
        ends = {n: sorted((k for k in points if k[2] == n), key=lambda k: k[4]) for n in ("off", "on")}
        self.assertLess(points[ends["off"][0]][0], points[ends["off"][-1]][0])  # towards the lower road
        self.assertLess(points[ends["on"][0]][0], points[ends["on"][-1]][0])  # away from it
        self.assertEqual({b[2:4] for a, b, x, y in links if a == ends["off"][-1] and (x, y) == (1, 0)}, {("low", False), ("low", True)})
        self.assertEqual({a[2:4] for a, b, x, y in links if b == ends["on"][0] and (x, y) == (1, 0)}, {("low", False), ("low", True)})

    def test_ends_of_two_regions_meet_and_open_ends_turn_round(self):
        lines = lambda x0, x1: {"hw": line("twin", [(x, 0) for x in range(x0, x1+1, 6)], 12.5)}
        points, links, ends = {}, [], []
        for area, x0, x1 in (("west", 0, 300), ("east", 300, 600)):
            open_ = []
            p, k = highway.network(lines(x0, x1), {"hw": {}}, {}, {(1, 0): (0., 0., 5., True)}, open_)
            name = lambda q: (area, *q) if isinstance(q[0], str) else q
            points.update({name(q): v for q, v in p.items()})
            links += [(name(a), name(b), *r) for a, b, *r in k]
            ends += [dict(e, area=area, out=list(map(name, e["out"])), into=list(map(name, e["into"]))) for e in open_]
        self.assertEqual([("west", "to"), ("east", "from"), ("east", "to")], [(e["area"], e["end"]) for e in ends])
        more, alone = highway.meet(ends, points)
        self.assertEqual([("east", "to")], [(e["area"], e["end"]) for e in alone])
        across = [(a, b) for a, b, *_ in more if a[0] != b[0]]
        self.assertEqual({("west", "east"), ("east", "west")}, {(a[0], b[0]) for a, b in across})
        self.assertTrue(all(points[a][1] == points[b][1] for a, b in across))  # each side of the road goes on
        self.assertEqual([], paths.stuck(points, links+more, set()))
        only = {k: v for k, v in points.items() if k[0] == "east"}  # the west isn't built: an island
        inner = [k for k in links if k[0] in only and k[1] in only]
        more, alone = highway.meet([e for e in ends if e["area"] == "east"], only)
        waiting = {k for e in alone for k in (*e["out"], *e["into"])}
        self.assertEqual([len(only)], [len(i) for i in paths.stuck(only, inner+more, waiting)])
        with self.assertRaises(ValueError):
            paths.stuck(only, inner+more, set())  # nothing waits for a neighbour: a mistake
        with self.assertRaises(ValueError):
            paths.stuck(only, inner, waiting)  # no way to turn round

    def test_refuses_a_ramp_against_the_traffic(self):
        with self.assertRaises(ValueError):
            self.network([(200, -16), (230, -18), (260, 40), (310, 60), (316, 120)][::1][:3]+[(290, 60), (284, 120)])

    def test_unbuilt_points_are_cut_off_and_sunk(self):
        tiles = {1955: paths.Tile()}
        car = (True, 0)
        paths.add(tiles, {k: (2900+20*n, -1000, 10, *car) for n, k in enumerate("abcd")}, [("a", "b", 1, 1), ("b", "c", 1, 1), ("c", "d", 1, 1)])
        old = {(1955, n): (*paths.place(raw), True) for n, raw in enumerate(tiles[1955].nodes)}
        gone = highway.unbuilt(old, [dict(ring=[[2930, -1010], [2970, -1010], [2970, -990], [2930, -990]])])
        self.assertEqual(gone, {(1955, 2), (1955, 3)})
        pairs = highway.cut(tiles, gone)
        self.assertEqual(pairs, {((1955, 1), (1955, 2)), ((1955, 2), (1955, 1))})
        self.assertEqual([len(r) for r in tiles[1955].links], [1, 1, 1, 1])
        self.assertEqual([paths.place(n)[2] for n in tiles[1955].nodes], [10, 10, highway.DEEP, highway.DEEP])

    def test_never_leaves_a_point_without_links(self):
        tiles = {1955: paths.Tile()}
        paths.add(tiles, {k: (2900+20*n, -1000, 10, True, 0) for n, k in enumerate("ab")}, [("a", "b", 1, 1)])
        with self.assertRaises(ValueError):
            highway.cut(tiles, {(1955, 1)})


class CityPlan(unittest.TestCase):
    def test_a_large_house_may_stand_on_a_gentle_bend(self):
        from pe_neighbourhood_plan import spot
        run = [(2*k, (k-15)**2/112) for k in range(31)]  # the street curves 2 away over 60
        self.assertIsNone(spot(run, 0, 58))
        self.assertIsNotNone(spot(run, 0, 58, 3.))

    def test_takes_away_the_hidden_one_of_two_sheets(self):
        from pe_road_cut import uncover
        points = [(0, 0, 0), (10, 0, 0), (0, 10, 0), (0, 0, 1), (10, 0, 1), (0, 10, 1)]
        plan, changed = dict(triangles=[(0, 1, 2), (3, 4, 5)]), {}
        uncover(plan, dict(points=points), changed, 2, 2)
        self.assertEqual(changed, {0: []})
        with self.assertRaises(SystemExit):
            uncover(plan, dict(points=points), {0: []}, 2, 2)


if __name__ == "__main__":
    unittest.main()
