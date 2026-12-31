"""Bare blocks of finished towns are filled on the ground as it lies in the game."""
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey"), str(ROOT/"tools/city-survey"), str(ROOT/"tools/city-rules")]
import fill_blocks as fill  # noqa: E402
from pe_region_complete import joined_thin  # noqa: E402


class Fill(unittest.TestCase):
    def test_a_triangle_covers_its_square_metres(self):
        cells = set(fill.cells_of([(0, 0, 0), (10, 0, 0), (0, 10, 0)]))
        self.assertIn((1, 1), cells)
        self.assertNotIn((9, 9), cells)

    def test_a_block_is_built_like_the_houses_round_it(self):
        shop, home = dict(name="shops", city="a"), dict(name="homes", city="b")
        houses = [(0, 0, shop), (10, 0, shop), (0, 12, shop), (300, 0, home), (310, 0, home)]
        self.assertEqual(fill.style_at(5, 5, houses)[0], shop)
        self.assertEqual(fill.style_at(300, 5, houses)[0], home)
        self.assertEqual(fill.style_at(5, 5, houses, own="b")[0], home)

    def test_a_lawn_that_belongs_to_a_building_is_ground_and_its_roof_is_not(self):
        flat = [(0, 0, 5), (10, 0, 5), (0, 10, 5)]
        self.assertTrue(fill.lying((*flat, "grasstype4", 1)))
        self.assertFalse(fill.lying((*flat, "roof_tiles", 1)))
        self.assertFalse(fill.lying((*flat[::-1], "grasstype4", 1)))
        self.assertFalse(fill.lying(((0, 0, 0), (10, 0, 0), (0, 1, 9), "grasstype4", 1)))

    def test_thin_strips_go_to_the_square_beside_them(self):
        strip, land = dict(part="thin"), dict(part="yard")
        groups = {(0, 0): [land], (1, 0): [strip], (9, 9): [strip]}
        joined_thin(groups)
        self.assertEqual(groups, {(0, 0): [land, strip]})

    def test_numbers_of_the_parts_never_meet(self):
        spans = sorted(v["model_ids"] for k, v in json.loads(fill.BOOK.read_text("utf-8")).items() if k != "about")
        self.assertTrue(all(a[1] < b[0] for a, b in zip(spans, spans[1:])))


if __name__ == "__main__":
    unittest.main()
