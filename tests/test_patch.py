"""Only what differs may go into a correction, and nothing of a later layer may be lost."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_patch as patch
from pe_prototype_formats import img
from pe_tile_release import members


def box(**parts):
    return img([(n+".dff", v.ljust(2048, b"\0")) for n, v in parts.items()])


class Merge(unittest.TestCase):
    def test_the_same_needs_nothing(self):
        self.assertEqual((None, []), patch.merge("a.img", box(a=b"1"), box(a=b"1"), box(a=b"9")))

    def test_only_the_changed_part_is_put_in(self):
        old, new, now = box(a=b"1", b=b"2"), box(a=b"1", b=b"3"), box(a=b"later", b=b"2")
        data, names = patch.merge("a.img", old, new, now)
        self.assertEqual(["b.dff"], names)
        self.assertEqual([b"later", b"3"], [v.rstrip(b"\0") for v in members(data).values()])

    def test_parts_can_go_and_come(self):
        data, _ = patch.merge("a.img", box(a=b"1", b=b"2"), box(a=b"1", c=b"3"), box(a=b"1", b=b"2"))
        self.assertEqual(["a.dff", "c.dff"], list(members(data)))

    def test_a_later_change_is_never_overwritten(self):
        with self.assertRaises(patch.Conflict):
            patch.merge("a.img", box(a=b"1"), box(a=b"2"), box(a=b"3"))
        with self.assertRaises(patch.Conflict):
            patch.merge("a.ipl", b"1", b"2", b"3")

    def test_lists(self):
        self.assertEqual((b"2", ["a.ipl"]), patch.merge("a.ipl", b"1", b"2", b"1"))

    def test_its_own_numbers_are_free_again(self):
        free = patch.with_own(lambda root, low, high: iter([12, 15]), {10, 11, 99})
        self.assertEqual([10, 11, 12, 15], list(free(None, 10, 20)))

    def test_a_file_keeps_its_place_within_its_type(self):
        before = patch.places(["d/pew_1/batch00000.img", "d/pew_1/batch00000.ide", "d/pew_1/place00004.ipl"])
        after = patch.places(["d/pew_2/batch00000.img", "d/pew_2/batch00001.img", "d/pew_2/batch00000.ide", "d/pew_2/place00009.ipl"])
        self.assertEqual("d/pew_2/place00009.ipl", after[".ipl", 0])
        self.assertEqual({(".img", 1)}, set(after)-set(before))


if __name__ == "__main__":
    unittest.main()
