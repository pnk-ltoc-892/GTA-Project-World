import sys
import unittest
from pathlib import Path
from struct import pack, unpack

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_test_marks as marks  # noqa: E402

FACTS = dict(stands=[40., 1, 0], build=[1., 0, 0], buildings=[200, 2])


class Marks(unittest.TestCase):
    def test_a_removed_region_is_told_from_one_to_build(self):
        self.assertEqual(marks.state(1, FACTS, "remove")[0], "REMOVED")
        self.assertEqual(marks.state(1, FACTS, "keep")[0], "TEST")

    def test_missing_roads_or_houses_count(self):
        self.assertEqual(marks.state(1, dict(FACTS, build=[6., 0, 0]), "keep")[0], "PARTLY")
        self.assertEqual(marks.state(1, dict(FACTS, buildings=[150, 100]), "keep")[0], "TO BUILD")

    def test_a_tint_keeps_every_shade_of_a_block_in_place(self):
        for a, b in ((0xffff, 0x0000), (0x0000, 0xffff), (0x07e0, 0xf800)):
            data = bytearray(pack("<2HI", a, b, 0b00011000))  # shades 0, 2, 1
            before = [marks.mean(a, b, s*0x55555555) for s in (0, 1, 2)]
            marks.tint(data, 0, (235, 30, 30), .4)
            c, d, bits = unpack("<2HI", data)
            for n, s in enumerate((0, 2, 1)):
                after = marks.mean(c, d, (bits >> 2*n & 3)*0x55555555)
                wanted = [u+(v-u)*.4 for u, v in zip(before[s], (235, 30, 30))]
                self.assertTrue(all(abs(u-v) < 14 for u, v in zip(after, wanted)), (a, b, s, after, wanted))

    def test_a_square_is_filled(self):
        self.assertEqual(len(list(marks.filled([[(0, 0), (500, 0), (500, 500), (0, 500)]]))), 64*64)


if __name__ == "__main__":
    unittest.main()
