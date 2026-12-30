import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from pe_make_way import unwanted, without  # noqa: E402

ROW = "{}, {}, 0, {}, {}, 0, 0, 0, 0, 1, {}"


class MakeWay(unittest.TestCase):
    def test_rows_go_with_their_distant_copy_and_the_others_keep_theirs(self):
        raw = "\r\n".join(["inst", ROW.format(1, "shop", 10, 10, 2), ROW.format(2, "house", 50, 50, 3), ROW.format(3, "lodshop", 10, 10, -1), ROW.format(4, "lodhouse", 50, 50, -1), "end", ""]).encode()
        new, taken = without(raw, [("shop", 11, 10)])
        self.assertEqual(["shop", "lodshop"], [p[1] for p in taken])
        self.assertEqual("\r\n".join(["inst", ROW.format(2, "house", 50, 50, 1), ROW.format(4, "lodhouse", 50, 50, -1), "end", ""]).encode(), new)

    def test_nothing_near_changes_nothing(self):
        raw = ("inst\r\n"+ROW.format(1, "shop", 10, 10, -1)+"\r\nend\r\n").encode()
        self.assertEqual((raw, []), without(raw, [("shop", 90, 10)]))

    def test_originals_and_lamps_stay(self):
        row = lambda kind, ours, touch, near: dict(kind=kind, ours=ours, touch=touch, near=near)
        found = [row("tree", None, ["hw"], None), row("lamp", "a", None, "x"), row("tree", "a", None, "x"), row("building", "a", ["hw"], None), row("building", "a", None, "x")]
        self.assertEqual(found[2:4], unwanted(found))


if __name__ == "__main__":
    unittest.main()
