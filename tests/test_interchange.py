from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tests")]

import pe_highway as H
import pe_highway_check as C
import pe_interchange as I


def solve(rows, faces=None):
    _, lines, made, _ = H.solve(ROOT, "test", under=lambda x, y: 5., area=dict(lines=rows))
    if faces is not None:
        faces += made
    return {n: dict(points=[(*p, z) for p, z in zip(v.pts, v.z)], dirs=v.dirs, half=v.shape["half"], halves=[v.half(k) for k in range(len(v.s))], steep=v.steep) for n, v in lines.items()}


class InterchangeTests(unittest.TestCase):
    def diamond(self, angle):
        x, y = {90: (0, 400), 70: (137, 376), 115: (-169, 362)}[angle]
        area = dict(lines=dict(under={"profile": "twin", "points": [[-x, -y], [x, y]], "from": 5.4, "to": 5.4}, over={"profile": "twin", "points": [[-400, 0], [400, 0]], "from": 5.4, "to": 5.4, "over": [[[0, 0], 5.4+I.RISE]]}),
                    interchanges=[dict(form="diamond", name="x", upper="over", lower="under")])
        ramps = I.rows(area)
        return area, ramps, solve(area["lines"] | ramps)

    def test_diamond_is_compact_and_every_ramp_joins(self):
        for angle in (90, 70, 115):
            area, ramps, lines = self.diamond(angle)
            self.assertEqual(4, len(ramps))
            self.assertLess(I.size(ramps)[0], 75)
            self.assertEqual([], C.loose(lines, dict(area, lines=area["lines"] | ramps)), angle)
            self.assertLess(max(lines[n]["steep"] for n in ramps), .1)

    def test_diamond_leaves_room_below_the_upper_road(self):
        _, ramps, lines = self.diamond(90)
        over = [c for c in C.crossings(lines) if c[0] == "over" and c[1] == "under"]
        self.assertTrue(over and all(c[4] >= C.ROOM for c in over))

    def test_fork_slips_join_both_roads(self):
        for stem in ([[0, 500], [0, 12.5]], [[250, 450], [0, 12.5]], [[0, -500], [0, -12.5]]):
            area = dict(lines=dict(through={"profile": "twin", "points": [[-400, 0], [400, 0]], "from": 5.4, "to": 5.4}, stem={"profile": "twin", "points": stem, "from": 5.4, "to": "through"}), interchanges=[dict(form="fork", name="y", stem="stem", through="through")])
            ramps = I.rows(area)
            self.assertEqual(2, len(ramps))
            self.assertEqual([], C.loose(solve(area["lines"] | ramps), dict(area, lines=area["lines"] | ramps)))

    def layers(self, faces, spots):
        """{place: how many road surfaces lie there}."""
        top, out = [f["p"] for f in faces if f["look"] in ("lane", "road", "median")], {}
        for x, y in spots:
            side = lambda a, b: (b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0])
            out[x, y] = sum(all(side(a, b) > 1e-6 for a, b in zip(t, t[1:]+t[:1])) for t in top)
        return out

    def test_a_joint_has_round_corners_without_holes_or_double_surface(self):
        rows, faces = dict(through={"profile": "twin", "points": [[-200, 0], [200, 0]], "from": 5.4, "to": 5.4}, link={"profile": "road", "points": [[0, 90], [0, 12.5]], "from": 5.4, "to": "through"}), []
        solve(rows, faces)
        found = self.layers(faces, [(x+.13, y+.17) for x in range(-24, 25) for y in range(2, 40)])
        self.assertLessEqual(max(found.values()), 1)
        self.assertTrue(all(n == 1 for (x, y), n in found.items() if y < 12 or abs(x) < 4.8))
        self.assertEqual([1, 1], [found[x+.13, 14.17] for x in (-8, 7)])  # inside the rounded corner
        self.assertEqual([0, 0], [found[x+.13, 22.17] for x in (-12, 11)])  # outside it

    def test_slip_lanes_grow_out_of_the_edge(self):
        area, faces = dict(lines=dict(through={"profile": "twin", "points": [[-400, 0], [400, 0]], "from": 5.4, "to": 5.4}, stem={"profile": "twin", "points": [[0, 500], [0, 12.5]], "from": 5.4, "to": "through"}),
                           interchanges=[dict(form="fork", name="y", stem="stem", through="through")]), []
        solve(area["lines"] | I.rows(area), faces)
        found = self.layers(faces, [(x+.13, y+.17) for x in range(-170, 170, 3) for y in range(-12, 170, 3)])
        self.assertLessEqual(max(found.values()), 1, [p for p, n in found.items() if n > 1][:9])
        self.assertTrue(all(n == 1 for (x, y), n in found.items() if abs(y) < 12))

    def test_a_road_joining_a_climbing_road_does_not_pass_over_it(self):
        climb = dict(half=12.5, points=[(x, 0., 50+.083*x) for x in range(-120, 121, 6)])
        fork = dict(half=12.5, points=[(-.4*y, -y, 50.-.02*y) for y in range(12, 120, 6)])
        self.assertEqual([], C.crossings(dict(climb=climb, fork=fork)))

    def test_a_low_bridge_over_a_road_is_still_found(self):
        under = dict(half=12.5, points=[(x, 0., 50.) for x in range(-120, 121, 6)])
        over = dict(half=5., points=[(0., y, 53.) for y in range(-120, 121, 6)])
        self.assertEqual([("over", "under", 1.5)], [(a, b, free) for a, b, _, _, free in C.crossings(dict(under=under, over=over))])


class Slopes(unittest.TestCase):
    def test_a_jump_at_the_end_of_a_link_is_found(self):
        from pe_highway_check import jumps
        level = [(x, 0., 60.+.05*x) for x in range(0, 60, 6)]
        self.assertEqual([], jumps(dict(a=dict(points=level))))
        self.assertEqual("a", jumps(dict(a=dict(points=level+[(60., 0., 60.)])))[0][0])


if __name__ == "__main__":
    unittest.main()
