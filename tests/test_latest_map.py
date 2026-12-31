"""The latest map: what doesn't stand goes, what stands stays; and the regions the owner marks."""
from pathlib import Path
from unittest import mock
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_latest_map as latest  # noqa: E402
import pe_map_regions as regions  # noqa: E402

GRASS, ROAD, HOUSE = (57, 105, 43), (0, 0, 0), (255, 255, 255)
JOB = dict(gone=[], stand=[], blocks=[], houses=[], bridges=[], open=True, is_open=lambda u, v: True, areas=[], bare=[], homes=[], places=[], build=[], shift=0)


def field(size=80):
    return [[GRASS]*size for _ in range(size)]


class Lines(unittest.TestCase):
    def test_a_crossing_road_does_not_make_a_line_stand(self):
        line = [(0, 0), (400, 0)]
        self.assertEqual(len(latest.lacks(line, lambda x, *_: 190 < x < 215)), 1)
        self.assertEqual(latest.lacks(line, lambda x, *_: not 190 < x < 215), [])  # and a small hole is none

    def test_a_block_with_a_park_or_enough_houses_is_not_bare(self):
        row = lambda i, n, area=2000, ours=None, plan="": dict(id=i, at=[0, 0], buildings=n, area=area, ours=ours, plan=plan)
        rows = [row("a", 0), row("b", 0, ours=[True, "x"]), row("c", 0, plan="open on purpose"), row("d", 2), row("e", 2, 9000), row("f", 5, 9000), row("g", 0, ours=[False, "x"])]
        blocks = [dict(id=c, shape=c) for c in "abcdefg"]
        self.assertEqual(latest.bare_blocks(rows, blocks, lambda x, y: True), ["a", "e", "g"])

    def test_a_half_built_line_is_cut_where_the_road_ends(self):
        line = [(0, 0), (400, 0)]
        off = latest.lacks(line, lambda x, *_: x < 200)
        self.assertAlmostEqual(off[0][0][0], 200, delta=8)
        self.assertAlmostEqual(latest.rest(line, off)[0][-1][0], 200, delta=8)


class Picture(unittest.TestCase):
    def test_a_missing_road_goes_and_the_one_it_meets_stays(self):
        rows = field()
        for n in range(80):
            for o in range(-3, 4):
                rows[40+o][n] = ROAD
                if n > 43:
                    rows[n][40+o] = ROAD
        new = latest.clear(rows, 80, dict(JOB, gone=[(3, [(40, 44), (40, 80)], False)], stand=[(3, [(0, 40.5), (80, 40.5)])]))
        self.assertEqual(new[40, 60], GRASS)
        self.assertNotIn((40, 40), new)
        self.assertNotIn((10, 40), new)

    def test_only_the_house_that_stands_stays(self):
        rows = field()
        for v in range(10, 18):
            for u in (*range(10, 18), *range(50, 58)):
                rows[v][u] = HOUSE
        new = latest.clear(rows, 80, dict(JOB, houses=[[(11, 11), (17, 11), (17, 17), (11, 17)]]))
        self.assertNotIn((14, 14), new)
        self.assertEqual(new[54, 14], GRASS)

    def test_pink_leaves_the_road_that_stands_in_sight(self):
        rows = field()
        for n in range(80):
            rows[40][n] = ROAD
        out = latest.marks(rows, {}, 80, dict(JOB, build=[(3, 7.2, [(40, 0), (40, 80)])]))
        self.assertEqual(out[40, 20], latest.PINK)
        self.assertNotIn((40, 40), out)


class Regions(unittest.TestCase):
    def test_every_region_is_named_once_and_holds_its_middle(self):
        rows = regions.regions()
        self.assertEqual(len({r["name"] for r in rows}), len(rows))
        self.assertTrue(all(regions.region_at(*r["at"]) == r["id"] for r in rows))
        self.assertTrue(all(2 < r["km2"] < 12 for r in rows))

    def test_a_choice_is_saved_and_taken_back(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(regions, "CHOICE", Path(folder)/"choice.json"):
            self.assertEqual(regions.choose({"2": "remove", "1": "keep"}), {"1": "keep", "2": "remove"})
            self.assertEqual(regions.choose({"1": ""}), {"2": "remove"})
            self.assertEqual(json.loads(regions.CHOICE.read_text("utf-8"))["choice"], {"2": "remove"})
            for wrong in ({"999": "keep"}, {"1": "delete"}, ["1"]):
                self.assertRaises(ValueError, regions.choose, wrong)

    def test_a_line_is_cut_at_the_border(self):
        with mock.patch.object(regions, "region_at", lambda x, y: 1 if x < 500 else 2):
            out = latest.by_region(3, "a", [(0, 0), (1000, 0)])
        self.assertEqual([(q[3], q[2]) for q in out], [(1, [(0, 0), (500, 0)]), (2, [(500, 0), (1000, 0)])])


if __name__ == "__main__":
    unittest.main()
