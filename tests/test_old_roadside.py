"""Choosing stops beside the original's own roads (tools/pe_old_roadside.py)."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey")]
import pe_old_roadside as tool  # noqa: E402
from pe_roadside import FAR  # noqa: E402

RULES = json.loads((ROOT/"config/roadside_communities.json").read_text("utf-8"))
RING = [(0., 0.)]*11


def spot(x, *kinds, rough=1.):
    return x, 0., 1, {k: (rough, RING) for k in kinds}


class Choose(unittest.TestCase):
    def pick(self, spots, near=lambda x, y: FAR, **rule):
        return tool.choose(spots, RULES, dict(dict(every=1000, most=30), **rule), near)

    def test_places_keep_their_distance(self):
        got = self.pick([spot(x, "hamlet", "farm") for x in range(0, 5000, 250)])
        at = sorted(r["at"][0] for r in got)
        self.assertGreater(len(at), 2)
        self.assertTrue(all(b-a >= 1000 for a, b in zip(at, at[1:])))

    def test_developed_land_comes_first(self):
        got = self.pick([spot(0, "hamlet"), spot(600, "hamlet")], near=lambda x, y: 100. if x == 600 else FAR)
        self.assertEqual([600], [r["at"][0] for r in got])

    def test_kinds_change_and_not_all_are_fuel(self):
        got = self.pick([spot(x, *RULES["kinds"]) for x in range(0, 10000, 1000)])
        fuel = sum("fuel" in r["kind"] for r in got)
        self.assertTrue(1 <= fuel <= len(got)/2)
        self.assertGreater(len({r["kind"] for r in got}), 2)

    def test_no_more_than_asked(self):
        self.assertEqual(2, len(self.pick([spot(x, "farm") for x in range(0, 9000, 1000)], most=2)))


class Kinds(unittest.TestCase):
    def test_a_known_kind_stays(self):
        self.assertEqual("road", tool.kind_of("anything", "road"))
        self.assertEqual("other", tool.kind_of("no such model", "other"))


    def test_a_meadow_is_land_and_a_tree_is_not(self):
        wide = dict(low=[-60, -60, 0], high=[60, 60, 12])
        self.assertTrue(tool.meadow(dict(wide, type="plant", covered=.5, walls=0., up=9000.)))
        self.assertFalse(tool.meadow(dict(wide, type="plant", covered=.01, walls=9000., up=.1)))
        self.assertFalse(tool.meadow(dict(type="plant", covered=.5, walls=0., up=9., low=[-3, -3, 0], high=[3, 3, 1])))
        self.assertFalse(tool.meadow(dict(wide, type="building", covered=.5, walls=0., up=9000.)))


class OnTop(unittest.TestCase):
    """A front of 80 along the x axis, the place behind it 40 deep; the building is 18 by 20."""
    ring = [(i*10., 0.) for i in range(9)]+[(80., 40.), (0., 40.)]

    def fits(self, height):
        return tool.on_top(self.ring, height, [18, 20])

    def test_level_ground(self):
        self.assertTrue(self.fits(lambda x, y: 5.))

    def test_a_gentle_rise_away_from_the_road_is_a_step_at_the_front(self):
        self.assertTrue(self.fits(lambda x, y: 5+y*.012))
        self.assertFalse(self.fits(lambda x, y: 5+y*.03))

    def test_one_level_stretch_is_enough(self):
        self.assertTrue(self.fits(lambda x, y: 5. if x > 40 else 5+(40-x)*.2))

    def test_no_ground_no_place(self):
        self.assertFalse(self.fits(lambda x, y: None))


if __name__ == "__main__":
    unittest.main()
