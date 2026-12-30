import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/city-rules")]
import split_region as split  # noqa: E402
import track_ends as t  # noqa: E402

ROAD = [((0., 100., 5.), (400., 100., 5.))]


def track(*points, kind="track"):
    return dict(type=kind, points=[list(p) for p in points], heights=[5.]*len(points))


class Tracks(unittest.TestCase):
    def test_open_end_is_led_to_the_road_round_a_hill(self):
        hill = lambda x, y: 40. if 60 < y < 80 and x < 250 else 5.
        way = t.lead((200., 0.), hill, ROAD)
        self.assertLess(abs(way[-1][0][1]-100), 13)
        self.assertTrue(all(z < 10 for _, z in way))
        self.assertIsNone(t.lead((200., 0.), lambda x, y: 40. if 60 < y < 80 else 5., ROAD))

    def test_way_never_runs_back_along_its_own_track(self):
        behind = [((-200., 0., 5.), (-200., 50., 5.))]
        own = [(-x, 0.) for x in range(0, 200, 10)]
        way = t.lead((0., 0.), lambda x, y: 5., behind, ours=own)
        self.assertTrue(all(abs(y) >= t.CLEAR-9 for (x, y), _ in way if x < -40 and x > -170))
        self.assertIsNone(t.lead((0., 0.), lambda x, y: 5., behind, level=20.))

    def test_line_on_an_original_road_and_lonely_track_are_left_out(self):
        lines = {"same": track((0, 104), (300, 104), kind="road"), "led": track((200, 0), (200, -200)), "lonely": track((200, -2000), (200, -2200))}
        near = lambda points: ROAD if any(abs(p[1]) < 400 for p in points) else []
        t.fit(lines, {}, near, lambda p: lambda x, y: 5., surface_near=lambda points: lambda x, y: abs(y-100) < 6)
        self.assertEqual(["led"], list(lines))
        self.assertLess(abs(lines["led"]["points"][0][1]-100), 13)
        self.assertEqual(len(lines["led"]["points"]), len(lines["led"]["heights"]))

    def test_track_starts_where_it_leaves_the_original_road(self):
        line = track((0, 100), (20, 100), (40, 100), (40, 60), (40, 20))
        self.assertTrue(t.off_road(line, lambda x, y: abs(y-100) < 6))
        self.assertEqual([[40, 100], [40, 60], [40, 20]], line["points"])
        self.assertFalse(t.off_road(line, lambda x, y: False))

    def test_tracks_that_meet_stay_together(self):
        lines = {"a": track((200, 0), (200, -200)), "b": track((200, -200), (200, -2000))}
        t.fit(lines, {}, lambda points: ROAD if any(p[1] > -100 for p in points) else [], lambda p: lambda x, y: 5.)
        self.assertEqual(["a", "b"], sorted(lines))


class Split(unittest.TestCase):
    def test_only_lines_south_of_the_edge_go_along_with_their_own_numbers(self):
        old = {"road_areas": {"99-old": dict(title="", stem="abc", model_ids=[100, 199], network="99-old-highways", leads={"N": 1, "S": 2}, add={"N": track((0, 50), (0, 90)), "S": track((0, -50), (0, -90))})},
               "highways": {"99-old-highways": dict(title="", stem="abd", model_ids=[200, 299], lines={"h": dict(points=[[0, 80], [0, 90]])})},
               "region_builds": {"99-old-city": dict(title="", place="", stem="abe", model_ids=[300, 399], seed=1, clear=["99-old"], areas=[])}}
        new = split.settings_of(old, "99-old", "98-new", 0, "South")
        self.assertEqual(["S"], list(new["road_areas"]["98-new"]["add"]))
        self.assertEqual({"S": 2}, new["road_areas"]["98-new"]["leads"])
        self.assertEqual({}, new["highways"]["98-new-highways"]["lines"])
        self.assertEqual([150, 199], new["road_areas"]["98-new"]["model_ids"])


if __name__ == "__main__":
    unittest.main()
