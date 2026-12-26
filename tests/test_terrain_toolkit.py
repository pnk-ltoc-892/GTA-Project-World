import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))

from pe_ground_scan import covered_by, fills, groups
from pe_missing_textures import dictionary, renamed, textures
from pe_region_stage import low_spots, text_of
from pe_sea_floor import AROUND, bed, curve, mesh, GENTLE, STEEP, seen, spread
from pe_water_release import extended, fewer, levels, list_entries, uncovered


class TerrainToolkitTests(unittest.TestCase):
    def test_steep_and_downward_faces_count_as_cover(self):
        up = [((0, 0, 0), (25, 0, 0), (0, 25, 90))]
        down = [tuple(reversed(up[0]))]
        self.assertEqual(covered_by(up, {(0, 0), (1, 1)}), {(0, 0)})
        self.assertEqual(covered_by(down, {(0, 0), (1, 1)}), {(0, 0)})

    def test_holes_are_grouped_largest_first_and_specks_are_not_filled(self):
        holes = groups({(0, 0), (1, 1), (2, 1), (40, 40)})
        self.assertEqual([len(g) for g in holes], [3, 1])
        entries = fills(holes, "hxo")
        self.assertEqual([(e["name"], e["cells"]) for e in entries], [("hxo00", [(0, 0)])])

    def test_saving_region_settings_changes_nothing_else(self):
        text = (ROOT/"config/regions.json").read_text("utf-8")
        self.assertEqual(text_of(json.loads(text)), text)

    def test_low_spots_ignore_the_shore(self):
        plan = dict(origin=(100, 200), step=10, land={(0, 0), (9, 9)}, z={(0, 0): -4., (9, 9): -4.}, shore={(0, 0): 5, (9, 9): 50})
        self.assertEqual(low_spots(plan), [(1, 190, 290, -4.)])

    def test_water_entries_count_shared_blocks_only(self):
        self.assertEqual(list_entries([(0, 0, 500, 500)]), 0)
        self.assertEqual(list_entries([(0, 0, 100, 100), (200, 0, 300, 100)]), 3)

    def test_repacked_water_covers_the_same_area_and_may_use_solid_land(self):
        old = [(0, 0, 100, 40), (0, 60, 100, 100), (0, 40, 20, 60)]
        same = fewer(old)
        self.assertEqual(sum((c-a)*(d-b) for a, b, c, d in same), 100*100-80*20)
        self.assertEqual(uncovered(old, same), 0)
        self.assertEqual(uncovered(old, same[:-1]) > 0, True)

    def test_ponds_keep_their_own_level(self):
        data = extended(b"processed\r\n", [[0, 0, 40, 40], [80, 0, 120, 40, 13]])
        self.assertEqual([b[4] for b in levels(data)], [0, 13])

    def test_sea_bed_gets_deeper_offshore_and_steeper_below_hills(self):
        for table in (GENTLE, STEEP):
            depths = [curve(table, d) for d in range(0, 1300, 25)]
            self.assertEqual(depths, sorted(depths))
        self.assertGreater(curve(STEEP, 50), 3*curve(GENTLE, 50))

    def test_hidden_deep_objects_are_not_a_bottom(self):
        self.assertIsNone(bed(((-1040., "other", "x"), (12., "terrain", "y"))))
        self.assertEqual(bed(((-9., "terrain", "x"), (12., "road", "y"))), -9.)
        self.assertEqual((seen([-9., 12.]), seen([4., 12.])), (-9., 4.))

    def test_sea_bed_reaches_under_what_surrounds_it(self):
        cells = {(0, 0)} | set(AROUND)
        points, triangles, _ = mesh({(0, 0)}, {k: -5. for k in cells})
        self.assertEqual((len(points), len(triangles)), (9, 8))
        for t in triangles:  # all face up
            a, b, c = (points[i] for i in t)
            self.assertGreater((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]), 0)

    def test_distance_from_the_coast_is_straight(self):
        inside = {(i, j) for i in range(6) for j in range(6)}
        self.assertAlmostEqual(spread([(0, 0)], inside)[3, 4][0], 5)

    def test_route_crossings_are_listed_with_their_banks(self):
        rows = json.loads((ROOT/"config/route_crossings.json").read_text("utf-8"))
        self.assertGreater(len(rows), 100)
        for r in rows:
            self.assertGreaterEqual(len(r["banks"]), 2)
            self.assertIn(r["kind"], ("road", "rail"))
            self.assertTrue(0 <= r["deck"] <= 1 and r["length"] >= 50)

    def test_a_stand_in_texture_keeps_its_pixels_under_the_new_name(self):
        from struct import pack
        body = pack("<II", 9, 0)+b"old".ljust(32, b"\0")+bytes(32)+b"pixels"
        inner = pack("<III", 1, len(body), 7)+body
        chunk = pack("<III", 0x15, len(inner), 7)+inner
        found, version = textures(dictionary([renamed(chunk, "new")], 7))
        self.assertEqual((list(found), version), (["new"], 7))
        self.assertTrue(found["new"].endswith(b"pixels"))


if __name__ == "__main__":
    unittest.main()
