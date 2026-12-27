"""The map correction: shifts reach the roads that need them and nothing else moves."""
from math import hypot
from pathlib import Path
from struct import pack
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_map_correct as correct  # noqa: E402
import pe_map_install as install  # noqa: E402
from pe_prototype_formats import img  # noqa: E402
from pe_world_radar import sample  # noqa: E402


class Correction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        roads = [(8000+x, 6000+y, -40, 30, .9, .2) for x in range(0, 1000, 60) for y in range(0, 1000, 60)]
        cls.points = correct.controls(roads+[(8500, 6500, 90, 90, .9, .2), (8500, 7900, 3, 2, .9, .85)])
        cls.land = {(i, j) for i in range(152, 170) for j in range(96, 112)}  # x 9500 to 10600, y 6000 to 7000
        cls.field = correct.solve(cls.points, cls.land, (60, 60, 60))

    def test_a_wrong_match_is_dropped(self):
        self.assertNotIn((90, 90), {q[2:] for q in self.points})

    def test_roads_get_their_shift_and_our_land_stays(self):
        u, v = correct.at(self.field, 8480, 6480)
        self.assertLess(hypot(u+40, v-30), 1)
        self.assertEqual(correct.at(self.field, 10000, 6500), (0, 0))
        self.assertEqual(correct.at(self.field, 100, 100), (0, 0))

    def test_the_picture_never_folds(self):
        for g in self.field:
            for j in range(correct.NY-1):
                for i in range(correct.NX-1):
                    self.assertLess(hypot(g[j][i+1]-g[j][i], g[j+1][i]-g[j][i]), correct.CELL)

    def test_colours_survive_packing(self):
        green, black = (57, 105, 41), (0, 0, 0)
        for block in ([green]*16, [green]*8+[black]*8):
            data = correct.encode(block)*4096
            for n, p in enumerate(block):
                self.assertLess(max(abs(a-b) for a, b in zip(sample(data, n % 4, n//4), p)), 9)


class Installing(unittest.TestCase):
    def archive(self, colours):
        """Two map images, as the game packs them, and a file that is no map image."""
        chunk = lambda kind, data: pack("<3I", kind, len(data), 0x1803FFFF)+data
        def texture(byte):
            head = bytearray(92)
            head[0:4], head[8:15], head[76:80] = pack("<I", 9), b"radar00", b"DXT1"
            head[80:84], head[88:92] = pack("<2H", 256, 256), pack("<I", 32768)
            return chunk(0x16, chunk(1, bytes(4))+chunk(0x15, chunk(1, bytes(head)+bytes([byte])*32768)))
        return img([("radar00.txd", texture(colours[0])), ("other.txd", b"x"*50), ("radar01.txd", texture(colours[1]))])

    def test_only_the_chosen_image_changes(self):
        before = self.archive((1, 2))
        after = install.patched(before, {1: bytes([7])*32768})
        self.assertEqual(install.differences(before, after), [1])
        self.assertEqual(after, self.archive((1, 7)))

    def test_changes_elsewhere_are_refused(self):
        before = self.archive((1, 2))
        at = before.index(b"x"*50)
        with self.assertRaises(ValueError):
            install.differences(before, before[:at]+b"y"+before[at+1:])
        with self.assertRaises(ValueError):
            install.patched(before, {1: b"short"})


if __name__ == "__main__":
    unittest.main()
