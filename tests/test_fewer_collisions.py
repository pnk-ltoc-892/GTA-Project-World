"""Collision files are joined without changing a shape, and patches still find each shape."""
from pathlib import Path
import sys
import unittest

sys.path[:0] = [str(Path(__file__).resolve().parents[1]/p) for p in ("tools", "tools/road-survey", "tools/city-rules")]
import pe_fewer_collisions as fewer  # noqa: E402
import pe_patch as patch  # noqa: E402
from pe_prototype_formats import col3, img  # noqa: E402
from pe_tile_release import members  # noqa: E402


def shape(name, number, high=0.):
    return col3([(0., 0., high), (4., 0., high), (0., 4., high)], [(0, 1, 2)], name, number, 1)


def files(data):
    return [n for n in members(data) if n.endswith(".col")]


class FewerCollisions(unittest.TestCase):
    def setUp(self):
        self.one, self.two, self.far = shape("one", 1), shape("two", 2), shape("far", 3)
        self.old = img([("one.dff", b"1"), ("a00.col", self.one), ("a01.col", self.two), ("a02.col", self.far)])
        self.spots = {"one": (10, 10), "two": (200, 10), "far": (9000, 10)}

    def test_neighbours_share_a_file(self):
        new = fewer.joined(self.old, self.spots)
        self.assertEqual(files(new), ["a00.col", "a02.col"])
        self.assertEqual(fewer.shapes_of(new), fewer.shapes_of(self.old))
        self.assertEqual(fewer.rest_of(new), fewer.rest_of(self.old))

    def test_no_file_grows_too_large(self):
        self.assertEqual(len(files(fewer.joined(self.old, self.spots, largest=len(self.one)))), 3)

    def test_unknown_places_stay_alone(self):
        self.assertEqual(len(files(fewer.joined(self.old, {}))), 3)

    def test_patch_after_joining(self):
        now, changed = fewer.joined(self.old, self.spots), shape("two", 2, 5.)
        new = img([("one.dff", b"1"), ("a00.col", self.one), ("a01.col", changed), ("a02.col", self.far), ("a03.col", shape("more", 4))])
        data, names = patch.merge("a.img", self.old, new, now)
        self.assertEqual(names, ["more", "two"])
        self.assertEqual(files(data), ["a00.col", "a02.col"])  # no new file for a new shape
        self.assertEqual(fewer.shapes_of(data), fewer.shapes_of(new))

    def test_patch_takes_a_shape_out(self):
        now = fewer.joined(self.old, self.spots)
        new = img([("one.dff", b"1"), ("a00.col", self.one), ("a01.col", self.two)])
        data, _ = patch.merge("a.img", self.old, new, now)
        self.assertEqual(fewer.shapes_of(data), fewer.shapes_of(new))

    def test_regrouping_is_no_difference(self):
        self.assertEqual(patch.merge("a.img", self.old, fewer.joined(self.old, self.spots), self.old), (None, []))


if __name__ == "__main__":
    unittest.main()
