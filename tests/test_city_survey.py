"""City survey: shapes, colours, sorting and fronts, on made-up data."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools/city-survey"))
import blocks  # noqa: E402
import grade  # noqa: E402
import models  # noqa: E402
import places  # noqa: E402
import plan  # noqa: E402
import sort_models  # noqa: E402


def house(w=10, d=8, h=5):
    """A plain box with a door on the side facing -y; faces wound outwards."""
    p = [(x, y, z) for z in (0, h) for x, y in ((0, 0), (w, 0), (w, d), (0, d))]
    quads = [((0, 1, 5, 4), "door1"), ((1, 2, 6, 5), "wall"), ((2, 3, 7, 6), "wall"), ((3, 0, 4, 7), "wall"), ((4, 5, 6, 7), "tiles")]
    return [(p[a], p[b], p[c], t) for q, t in quads for a, b, c in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]


class Shapes(unittest.TestCase):
    def test_outline_and_rectangle(self):
        cells = [(u, v) for u in range(10) for v in range(4)]
        ring = blocks.simple(blocks.outline(cells), .5)
        self.assertEqual(sorted(ring), [(0, 0), (0, 4), (10, 0), (10, 4)])
        self.assertEqual(blocks.rectangle(ring)[2:4], [10, 4])

    def test_outline_with_touching_corners(self):
        ring = blocks.outline([(0, 0), (1, 1)])
        self.assertGreaterEqual(len(ring), 4)

    def test_narrow_neck_is_split_and_nothing_is_lost(self):
        cells = [(u, v) for u in range(30) for v in range(30)]+[(u, 15) for u in range(30, 40)]+[(u, v) for u in range(40, 70) for v in range(30)]
        parts = blocks.split(cells)
        self.assertEqual(len(parts), 2)
        self.assertEqual(sum(map(len, parts)), len(cells))

    def test_map_colours(self):
        row = [(255, 255, 255), (152, 152, 152), (0, 0, 0), (220, 232, 231), (225, 225, 225)]
        self.assertEqual(list(blocks.classes([row])[0]), [blocks.B, blocks.P, blocks.R, blocks.N, blocks.B])


class Models(unittest.TestCase):
    def test_house_is_a_building_with_its_door_side(self):
        found = models.measure(house())
        self.assertGreater(found["tall"], .9)
        side = max(range(4), key=found["fronts"].__getitem__)
        self.assertEqual((found["axis"]+90*side) % 360, 270)
        v = dict(found, name="house01", section="objs", category="other", dictionary="x")
        self.assertEqual(sort_models.kind(v, set())[:2], ("building", "house"))

    def test_closed_open_and_inward_shapes(self):
        whole, cut = models.measure(house()), models.measure(house()[4:])
        self.assertEqual((whole["gap"], whole["outward"]), (0, 1))
        self.assertGreater(cut["gap"], .15)
        room = models.measure([(a, c, b, t) for a, b, c, t in house()[:8]]+house()[8:])
        self.assertEqual(room["outward"], 0)
        v = dict(room, name="house01", section="objs", category="other", dictionary="x")
        self.assertEqual(sort_models.kind(v, set())[0], "interior")

    def test_textures_tell_trailers_containers_and_trees_apart(self):
        for texture, want in (("trail_wall1", ("building", "house")), ("frate64_red", ("structure", "")), ("sm_redwood_branch", ("plant", "")), ("200peachtreetx3", ("building", "house")), ("streetwall", ("building", "house"))):
            v = dict(models.measure([(a, b, c, texture) for a, b, c, _ in house()]), name="house144", section="objs", category="other", dictionary="x")
            self.assertEqual(sort_models.kind(v, set())[:2], want)

    def test_front_faces_the_street(self):
        v = models.measure(house())
        street = {(i, -1): [(-100, -12, 0, 100, -12, 0)] for i in range(-3, 4)}
        side, far, sure = places.front(v, (0, 0, 0), (0, 0, 0, 1), street)
        self.assertEqual((v["axis"]+90*side) % 360, 270)
        self.assertEqual((far[side], sure), (12, "sure"))

    def test_dxt1_block(self):
        data = (0xF800).to_bytes(2, "little")+(0).to_bytes(2, "little")+bytes(4)
        self.assertEqual(set(models.pixels(data, b"DXT1", None, 16, 4, 4, False)), {(255, 0, 0)})


class Blocks(unittest.TestCase):
    def test_cover(self):
        shape = [[0, 0], [10, 0], [10, 10], [0, 10]]
        self.assertEqual(grade.cover(shape, [[[-1, -1], [11, -1], [11, 11], [-1, 11]]]), 1)
        self.assertLess(grade.cover(shape, [[[0, 0], [5, 0], [5, 10], [0, 10]]]), .6)


class Plan(unittest.TestCase):
    def test_close_points_are_one_place(self):
        self.assertEqual(len(plan.merge([(0, 0), (100, 0), (200, 0), (1000, 0)])), 2)

    def test_need_by_size_rate_and_what_stands(self):
        self.assertEqual(plan.need(1.2, 250, "police station", 1), 2)
        self.assertEqual(plan.need(1.2, 20, "police station", 0), 1)
        self.assertEqual(plan.need(1.2, 20, "police station", 0, True), 0)
        self.assertEqual(plan.need(5, 250, "stadium or arena", 0), 1)  # by city, not by area
        self.assertEqual(plan.need(1.2, 20, "police station", 5), 0)

    def test_ranking_prefers_the_right_use_and_drops_blind_boxes(self):
        base = {"box": [0, 0, 14, 12], "tall": 1, "roof": 6, "areas": {"Los Santos": 1}, "front_sure": "sure", "fronts": [1, 0, 0, 0]}
        stock = {"a": dict(base, use="house"), "b": dict(base, use="shop"), "c": dict(base, use="house", fronts=[0]*4), "d": dict(base, use="house", roof=60), "e": dict(base, use="house")}
        shape = {"rect": [0, 0, 14, 12, 0], "fill": 1, "fits": list("abcde")}
        found = plan.rank(shape, "homes", stock, ["Los Santos", "San Fierro"], {**dict.fromkeys("abcd", 0), "e": 3}, {"x"})
        self.assertEqual([m for _, m in found], ["a", "e", "b"])


if __name__ == "__main__":
    unittest.main()
