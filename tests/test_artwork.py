from pathlib import Path
from struct import pack, unpack_from
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_artwork as art  # noqa: E402


def old(name, size=32):
    body = bytes(8)+name.encode().ljust(32, b"\0")+bytes(48)+pack("<I", size)+bytes(size)
    inner = pack("<3I", 1, len(body), 7)+body+pack("<3I", 3, 0, 7)
    return pack("<3I", 0x15, len(inner), 7)+inner


def book(*names):
    body = pack("<3I2H", 1, 4, 7, len(names), 0)+b"".join(map(old, names))+pack("<3I", 3, 0, 7)
    return pack("<3I", 0x16, len(body), 7)+body


class Artwork(unittest.TestCase):
    def test_a_flat_block_keeps_its_colour(self):
        a, b, bits = unpack_from("<HHI", art.block([(0, 0, 255)]*16))
        self.assertEqual((a, b, bits), (0xF800, 0xF800, 0))

    def test_two_colours_stay_apart_and_the_block_has_four_colours(self):
        a, b, bits = unpack_from("<HHI", art.block([(0, 0, 0)]*8+[(255, 255, 255)]*8))
        self.assertGreater(a, b)
        self.assertEqual({bits >> 2*i & 3 for i in range(8)}, {1})
        self.assertEqual({bits >> 2*i & 3 for i in range(8, 16)}, {0})

    def test_only_the_named_texture_changes(self):
        data = book("map", "back2")
        new = art.exchanged(data, {"back2": (8, 8, [bytes(32)])})
        self.assertEqual([n for *_, n in art.pieces(new)], ["map", "back2"])
        a, b, _ = next(art.pieces(new))
        self.assertEqual(new[a:b], old("map"))
        self.assertEqual(unpack_from("<I", new, 4)[0], len(new)-12)
        with self.assertRaises(ValueError):
            art.exchanged(data, {"back9": (8, 8, [bytes(32)])})

    def test_a_name_never_moves_the_rest_of_the_file(self):
        for rows in art.NAMES.values():
            for a, b in rows:
                self.assertEqual(len(a), len(b))
                self.assertEqual(len(art.renamed(b"x"+a+b"y", [(a, b)])), len(a)+2)
        with self.assertRaises(ValueError):
            art.renamed(b"nothing", [(b"old", b"new")])

    def test_a_folder_says_what_a_picture_is_for(self):
        names = ["01_Startup/a.png", "02_First_Load/a.png", "01_Title/a.png", "x/03_Menu/a.PNG", "04_Loading/a.png", "04_Loading/a.txt", "a.png"]
        self.assertEqual([art.kind(n) for n in names], ["logo", "title", "title", "menu", "loading", None, None])

    def test_the_first_picture_has_to_fit(self):
        png = b"\x89PNG\r\n\x1a\n"+bytes(20)+b"IEND"+bytes(4)
        core = b"code"+pack("<3I", len(png), 0, 0)+png+b"rest"
        new = art.opened(core, b"JPEG")
        self.assertEqual(len(new), len(core))
        self.assertEqual(unpack_from("<I", new, 4)[0], 4)
        with self.assertRaises(ValueError):
            art.opened(core, bytes(99))


if __name__ == "__main__":
    unittest.main()
