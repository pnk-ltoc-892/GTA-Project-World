"""The draft layout: roads that lead nowhere go, the rest stays connected; the edge follows the rivers; removed regions wait in later/."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import pe_layout_trim as layout  # noqa: E402
import pe_map_regions as regions  # noqa: E402

HIGHWAY, STREET, ROAD, TRACK, RAIL = 0, 3, 4, 5, 6
MAIN = [ROAD, "main", [(0, 0), (1000, 0), (2000, 0)]]
SIDE = [ROAD, "side", [(0, 0), (0, 1000), (2000, 1000), (2000, 0)]]


def trim(build, stand=(MAIN, SIDE), homes=(), places=(), later=()):
    keep, gone, dead, _ = layout.trim([list(q) for q in stand], build, homes, places, later)
    return [q[1] for q in keep], [q[1] for q in gone], [q[1] for q in dead]


class Trim(unittest.TestCase):
    def test_a_road_between_two_roads_stays_and_one_into_open_land_goes(self):
        keep, gone, _ = trim([[ROAD, "through", [(1000, 0), (1000, 1000)], 1], [TRACK, "open", [(500, 0), (500, -600)], 1]])
        self.assertEqual((keep, gone), (["through"], ["open"]))

    def test_a_road_to_a_house_or_a_special_place_stays(self):
        line = [[TRACK, "farm", [(500, 0), (500, -600)], 1]]
        self.assertEqual(trim(line, homes=[(520, -650)])[0], ["farm"])
        self.assertEqual(trim(line, places=[(600, -780)])[0], ["farm"])

    def test_a_line_is_cut_back_to_its_last_junction(self):
        keep, gone, _ = layout.trim([MAIN, SIDE], [[ROAD, "long", [(1000, 0), (1000, 1800)], 1]], [], [])[:3]
        self.assertEqual([round(q[2][-1][1]) for q in keep], [1000])
        self.assertEqual([round(q[2][0][1]) for q in gone], [1000])

    def test_what_hangs_on_a_road_into_a_removed_region_goes_with_it(self):
        build = [[ROAD, "a", [(500, 0), (500, -500)], 1], [ROAD, "b", [(500, -500), (500, -900)], 2], [STREET, "c", [(500, -500), (800, -500)], 1]]
        self.assertEqual(trim(build)[0], ["a", "b", "c"][:0])
        self.assertEqual(sorted(trim(build, later={2})[1]), ["a", "c"])

    def test_closing_a_gap_before_an_old_dead_end_helps_nobody(self):
        keep, gone, dead = trim([[ROAD, "gap", [(500, -100), (500, -300)], 1]], stand=(MAIN, SIDE, [ROAD, "stub", [(500, 0), (500, -100)]], [ROAD, "far", [(500, -300), (500, -700)]]))
        self.assertEqual((keep, gone, sorted(dead)), ([], ["gap"], ["far", "stub"]))

    def test_a_road_does_not_give_a_railway_an_end(self):
        self.assertEqual(trim([[RAIL, "rail", [(1000, 0), (1000, 1000)], 1]])[1], ["rail"])


class Edge(unittest.TestCase):
    def test_every_region_lies_on_its_own_side_of_the_rivers(self):
        for r in regions.regions():
            self.assertEqual(regions.beyond(*r["at"]), r["id"] in regions.NORTH, r["name"])

    def test_no_kept_town_is_cut_by_the_edge(self):
        for x0, y0, x1, y1 in ((1400, 4400, 3400, 6062), (-2214, 5691, -414, 7491), (5500, 3700, 7700, 5400), (9400, 8700, 11200, 11300), (14900, 8300, 16300, 10100)):  # Basin town, Rose City, Anywhere City, Carcer City, Upstate's towns
            self.assertFalse(any(regions.beyond(x, y) for x in range(x0, x1, 100) for y in range(y0, y1, 100)))


class Later(unittest.TestCase):
    def test_removed_regions_wait_apart_with_everything_they_need(self):
        plans = json.loads((ROOT/"config/region_plans.json").read_text("utf-8"))
        text = (ROOT/"later/README.md").read_text("utf-8")
        for region in plans["later"]:
            self.assertFalse((ROOT/f"config/region_settings/{region}.json").exists())
            for file in (f"plans/{region}.md", f"settings/{region}.json", f"tools/by_hand/{region}.py"):
                self.assertTrue((ROOT/"later"/file).exists(), file)
        for r in regions.regions():
            if r["id"] in regions.NORTH:
                self.assertIn(f"## {r['id']}. {r['name']}", text)


if __name__ == "__main__":
    unittest.main()
