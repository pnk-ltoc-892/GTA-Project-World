import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools"), str(ROOT/"tools/road-survey")]
import pe_mend_ground as mend  # noqa: E402


class Plates(unittest.TestCase):
    def test_groups(self):
        cells = [(0, 0), (1, 1), (5, 0)]
        self.assertEqual(len(mend.grouped(cells)), 2)
        self.assertEqual(len(mend.grouped(cells, 4)), 1)

    def test_squares(self):
        box = 0, 0, 2.5*mend.TILE, mend.TILE
        rows = mend.squares(box)
        self.assertEqual(sum((c-a)*(d-b) for a, b, c, d in rows), 2.5*mend.TILE**2)
        self.assertTrue(all(c-a <= mend.TILE and d-b <= mend.TILE for a, b, c, d in rows))
        self.assertEqual(len(mend.squares((12340, 2780, 12480, 2960))) >= 1, True)

    def test_even_slope(self):
        hole = {(i, j) for i in range(1, 9) for j in range(1, 9)}
        rim = {k: float(k[0]) for k in mend.ring(hole)}
        z = mend.settle(hole, rim)
        for (i, _), h in z.items():
            self.assertAlmostEqual(h, i, delta=.05)

    def test_bridge_is_no_rim(self):
        rim = {(i, 0): 5.+.2*i for i in range(10)} | {(i, 4): 30. for i in range(4)}
        self.assertEqual(set(mend.usual(rim)), {(i, 0) for i in range(10)})

    def test_plate_stays_below_standing_ground(self):
        self.assertAlmostEqual(mend.below(15.9, [13.9]), 13.9-mend.UNDER)  # a road below: the plate goes under it
        self.assertAlmostEqual(mend.below(10., [10.]), 10.-mend.UNDER)     # the same height would flicker
        self.assertEqual(mend.below(10., [18.]), 10.)                      # a bridge above changes nothing
        self.assertEqual(mend.below(30., [5.]), 30.)                       # nor does ground far below, at the foot of a cliff
        self.assertEqual(mend.below(10., []), 10.)

    def test_rim_does_not_tilt_through_the_road(self):
        z = {(0, 0): 7.4, (1, 0): 9.4, (2, 0): 9.6}
        self.assertEqual(mend.tucked(z, {(0, 0): 7.4}), {(0, 0): 7.4, (1, 0): 7.4, (2, 0): 9.6})  # only the corner beside the road goes down
        slope = {(0, 0): 7.4, (1, 0): 8.4}
        self.assertEqual(mend.tucked(slope, dict(slope)), slope)                                    # under a slope nothing moves
        self.assertEqual(mend.tucked({(0, 0): 13.8, (1, 0): 20.2}, {(0, 0): 13.8, (1, 0): 20.2})[1, 0], 13.8)  # below a bridge beside a road

    def test_plate_covers_the_hole(self):
        hole = {(0, 0)}
        z = {k: 1. for k in mend.ring(hole) | hole}
        rows = mend.faces(hole, z)
        size = sum(abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2 for a, b, c in rows)
        self.assertAlmostEqual(size, 4*mend.STEP**2)
        self.assertTrue(all((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]) > 0 for a, b, c in rows))  # seen from above

    def test_soil_before_paving_before_road(self):
        names = ["pchroaddark1", "concretenewb256", "ce_ground02_grass", "road_grass"]
        self.assertEqual(sorted(names, key=mend.rank)[:2], ["ce_ground02_grass", "concretenewb256"])


class Textures(unittest.TestCase):
    def test_cut_off_name(self):
        long = "freeways2_sfse_dt_road2grasstype4"
        self.assertEqual(mend.stand_in(long, {long[:31]}, {}), long[:31])
        self.assertIsNone(mend.stand_in("gone", {"other"}, {}))
        self.assertEqual(mend.stand_in("gone", {"other"}, {"gone": "other"}), "other")

    def test_renamed_in_place(self):
        name = b"longname\0\0\0\0"
        raw = bytearray(b"xx\x02\x00\x00\x00"+len(name).to_bytes(4, "little")+b"\1\2\3\4"+name+b"end")
        size = len(raw)
        self.assertEqual(mend.renamed(raw, "longname", "short"), 1)
        self.assertEqual(len(raw), size)
        self.assertIn(b"short\0", raw)
        with self.assertRaises(ValueError):
            mend.renamed(raw, "short", "far too long a name")


if __name__ == "__main__":
    unittest.main()
