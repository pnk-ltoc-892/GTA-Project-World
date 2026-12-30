"""Points of raised roads lie on their surface, the rounding of the corners allowed for (tools/pe_paths.py)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import pe_paths as tool  # noqa: E402

A, B, C, D = (0, -5, 10), (2.797, -5, 10), (2.797, 5, 10), (0, 5, 10)
FACES = [dict(p=p, lift=(0, 0, 0), look="road") for p in ((A, B, C), (A, C, D))]


class OnRoad(unittest.TestCase):
    def test_end_just_past_the_rounded_face_is_on_the_road(self):
        tool.on_road({("r", 0, "l", False, 1): (2.8, 0, 10)}, FACES)

    def test_point_beside_or_above_the_road_is_refused(self):
        for place in ((2.9, 0, 10), (1, 0, 11), (2.8, 0, 11)):
            with self.assertRaises(ValueError):
                tool.on_road({("r", 0, "l", False, 1): place}, FACES)


class StreetEnds(unittest.TestCase):
    def street(self, look):
        edge = dict(type="street", a=0, b=1, points=[(0, 0), (60, 0)], s=(0, 60))
        flat = lambda x0, x1, k, z: [dict(p=p, lift=(0, 0, 0), look=k) for p in (((x0, -5, z), (x1, -5, z), (x1, 5, z)), ((x0, -5, z), (x1, 5, z), (x0, 5, z)))]
        return dict(edges={"s": edge}, nodes=[(0, 0), (60, 0)], area={"box": [0, 0, 1, 1]}, faces=flat(0, 60, look, 10)+flat(60, 63, "pave", 10.0001)+flat(-3, 0, "pave", 10.0001))

    def points(self, look):
        return tool.network(self.street(look), dict(area="t", leave=[], one_way={}, joins={}, crossings=[]), {}, whole=False)[0]

    def test_street_end_shared_with_the_pavement_edge(self):
        cars = [v for k, v in self.points("street").items() if k[0] == "car"]
        self.assertEqual({0, 60}, {v[0] for v in cars} & {0, 60})

    def test_street_that_is_all_pavement_is_refused(self):
        with self.assertRaises(ValueError):
            self.points("pave")
