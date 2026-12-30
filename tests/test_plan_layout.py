"""The layout decisions for the regions still to build, and what the viewer takes for finished: plan_layout.py, pe_map_things.py, pe_map_game.py."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-survey"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-rules")]
import pe_map_game as game  # noqa: E402
import pe_map_things as T  # noqa: E402
import plan_layout as L  # noqa: E402


def line(**more):
    return dict(dict(id="OR-TEST1", kind="road", steepest=5., parts=[], works=[]), **more)


class Verdicts(unittest.TestCase):
    def test_a_plain_road_is_no_trouble(self):
        self.assertEqual(L.trouble(line(), False, {}), (0, []))

    def test_tunnels_and_steep_roads_weigh_most(self):
        bridge = L.trouble(line(parts=[dict(kind="bridge", start=0, end=50)]), False, {})[0]
        tunnel = L.trouble(line(parts=[dict(kind="tunnel", start=0, end=50)]), False, {})[0]
        steep, told = L.trouble(line(steepest=20.), False, {})
        self.assertGreater(tunnel, bridge)
        self.assertGreater(steep, bridge)
        self.assertEqual(told, ["climbs 20%"])

    def test_a_track_needs_no_bridge_the_builder_never_made(self):
        parts = [dict(kind="bridge", start=0, end=30)]
        self.assertGreater(L.trouble(line(kind="track", parts=parts), False, {})[0], 3)
        self.assertLess(L.trouble(line(parts=parts), False, {})[0], 3)

    def test_a_slope_found_by_the_last_cut_counts(self):
        self.assertIn("climbs 30%", L.trouble(line(), True, {"OR-TEST1": 30.})[1])

    def test_large_regions_are_split(self):
        self.assertEqual(L.part("06-central-city", (6000, 9000)), "Central city, south")
        self.assertEqual(L.part("06-central-city", (6000, 10000)), "Central city, north")
        self.assertEqual(L.part("10-redland-and-leftovers", (9000, 4100)), "The south, below Anywhere City")
        self.assertEqual(L.part("02-half-built-city", (12000, -2000)), "02-half-built-city")


class WhatStands(unittest.TestCase):
    def test_our_own_ground_is_no_road(self):
        for name in ("norrun034", "norgre055", "souswa12", "vicgap7"):
            self.assertTrue(game.is_ground(name), name)
        for name in ("gap012", "pemiss4", "leftrds001", "argalroad12", "southhwy3"):
            self.assertFalse(game.is_ground(name), name)

    def test_only_the_missing_services_of_a_built_town_are_open(self):
        plan = dict(essential=[dict(service="church"), dict(service="bar"), dict(service="bar")], open_blocks=[dict(kind="park"), dict(kind="square")])
        city = dict(services=[dict(service="bar"), dict(service="church")], grounds={"3": dict(kind="park")})
        services, blocks = T.still_open(plan, city)
        self.assertEqual([s["service"] for s in services], ["bar"])
        self.assertEqual([b["kind"] for b in blocks], ["square"])
        self.assertEqual(len(T.still_open(plan, {})[0]), 3)


if __name__ == "__main__":
    unittest.main()
