from pathlib import Path
from struct import pack, unpack_from
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))

import pe_original_trim as T
from pe_prototype_formats import dff

QUADS = [(0, 0, 0), (1, 0, 0), (1, 0, 3), (0, 0, 3), (50, 0, 0), (51, 0, 0), (51, 0, 3), (50, 0, 3)]
FACES = [(0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7)]


def model():
    return bytearray(dff(QUADS, FACES, [(0., 0.)]*8, ("plant",), "thing", colors=([(9, 9, 9, 255)]*8,)*2))


class TrimTests(unittest.TestCase):
    def test_only_the_plant_on_the_road_is_hidden(self):
        raw = model()
        m = dict(mesh=raw, solid=bytearray(pack("<4sI", b"COL3", 112)+bytes(112)), x=0., y=0., z=0.)
        size = len(raw)
        T.clear_plants(m, T.Space([("a", 50., 2., 0., 5.)]), ["plant"])
        left = [t for t, _, _ in T.Mesh(raw).faces() if len(set(t)) == 3]
        self.assertEqual({i for t in left for i in t}, {0, 1, 2, 3})
        self.assertEqual(len(raw), size)

    def test_a_mound_goes_below_the_road(self):
        raw = model()
        mesh = T.Mesh(raw)
        mesh.lower(2, -1.5)
        self.assertAlmostEqual(mesh.vertices()[2][2], -1.5)
        self.assertEqual(mesh.vertices()[3], (0., 0., 3.))

    def test_pieces_on_one_spot_are_one_plant(self):
        points = [(0, 0, 0), (1, 0, 0), (1, 0, 3), (.5, -.5, 0), (.5, .5, 0), (.5, .5, 3), (9, 0, 0), (10, 0, 0), (10, 0, 3)]
        self.assertEqual(sorted(len(g[0]) for g in T.parts(points, [((0, 1, 2), 0, 0), ((3, 4, 5), 0, 0), ((6, 7, 8), 0, 0)])), [1, 2])

    def test_wider_pavement_counts_as_road(self):
        road = T.Space([("a", x, 0., 2., 5.) for x in range(0, 40, 2)])
        faces = [dict(p=[(10, 0, 2), (20, 0, 2), (15, 9, 2)])]
        rows = T.paving(faces, road)
        self.assertTrue(rows)
        self.assertTrue(all(r[2] > 4 for r in rows))  # only what lies outside the even width
        self.assertIsNone(road.hit((14, 7, 3), (16, 7, 3), (15, 8, 3)))
        self.assertIsNotNone(T.Space(rows).hit((14, 7, 3), (16, 7, 3), (15, 8, 3)))

    def test_names_fit_the_collision_record(self):
        m = dict(name="swampplants93_with_a_long_name", solid=bytearray(120))
        T.finish(m, 14320)
        self.assertLess(len(m["title"]), 22)
        self.assertEqual(unpack_from("<H", m["solid"], 30)[0], 14320)


if __name__ == "__main__":
    unittest.main()
