from copy import deepcopy
from pathlib import Path
from struct import pack
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import pe_paths as paths  # noqa: E402

GAME = paths.game_folder(ROOT)/paths.ARCHIVE


def archive(tiles):
    head, body, start = b"VER2"+pack("<I", len(tiles)), b"", (8+32*len(tiles)+2047)//2048
    for t, raw in tiles.items():
        head += pack("<I2H24s", start+len(body)//2048, len(raw)//2048, 0, f"nodes{t}.dat".encode())
        body += raw
    return head+bytes(start*2048-len(head))+body


class Paths(unittest.TestCase):
    """Two tiles side by side: 1955 has a street and a walk, 1956 is empty."""
    def setUp(self):
        self.tiles = {1955: paths.Tile(), 1956: paths.Tile()}
        car, walk = (True, 0), (False, 16)
        paths.add(self.tiles, {"a": (2900, -1000, 10, *car), "b": (2920, -1000, 10, *car), "p": (2900, -990, 10, *walk), "q": (2920, -990, 10, *walk)},
                  [("a", "b", 1, 1), ("p", "q", 1, 1)])
        self.before = archive({t: paths.encode(v) for t, v in self.tiles.items()})
        self.points = {"c": (2990, -1000, 12, *car), "d": (3010, -1000, 12, *car), "r": (2990, -990, 12, *walk)}
        self.where = paths.add(self.tiles, self.points, [((1955, 1), "c", 1, 1), ("c", "d", 1, 1), ("r", (1955, 3), 1, 1)])

    def after(self):
        return paths.patched(self.before, {t: paths.encode(v) for t, v in self.tiles.items()})

    def test_joins_old_points_and_renumbers_walkers(self):
        self.assertEqual((self.where["c"], self.where[1955, 3], self.where["r"]), ((1955, 2), (1955, 4), (1955, 5)))
        self.assertEqual(paths.checked(self.before, self.after(), self.points, self.where), dict(points=3, driving=2, links=4, tiles_changed=2))

    def test_lane_belongs_to_lower_end_and_points_to_it(self):
        reference = self.tiles[1956].links[0][0][2]
        self.assertEqual(reference >> 16, 1955)
        lane = self.tiles[1955].lanes[reference & 65535]
        self.assertEqual(lane[4:12], pack("<2H2b2B", 1955, 2, -100, 0, 0, 9))

    def test_faults_are_found(self):
        def one_way(t): t[1956].links[0].clear()
        def moved(t): t[1955].nodes[0] = paths.node(1955, 0, (2901, -1000, 10), True, 0)
        def cut(t): t[1955].links[0].clear()
        good = deepcopy(self.tiles)
        for fault in (one_way, moved, cut):
            with self.subTest(fault.__name__):
                self.tiles = deepcopy(good)
                fault(self.tiles)
                with self.assertRaises(ValueError):
                    paths.checked(self.before, self.after(), self.points, self.where)

    def test_refuses_bad_links(self):
        for link in (("c", "r", 1, 1), ("c", "d", 1, 1), ("c", "c", 1, 1)):
            with self.assertRaises(ValueError):
                paths.add(self.tiles, {}, [tuple(self.where[k] if isinstance(k, str) else k for k in link)])

    def test_one_way_lanes_leave_the_owner(self):
        paths.add(self.tiles, {"e": (2990, -1040, 12, True, 0), "f": (2990, -1060, 12, True, 0)}, [("e", "f", 2, 0)])
        self.assertEqual(self.tiles[1955].lanes[-1][10:12], bytes((0, 2 << 3)))

    def test_cars_must_get_in_and_out(self):
        points = {k: (0, 0, 0, True, 0) for k in "abc"}
        both = [((1, 1), "a", 1, 1), ("a", "b", 1, 1)]
        self.assertEqual(paths.trapped(points, [*both, ("b", "c", 1, 1)]), set())
        self.assertEqual(paths.trapped(points, [*both, ("b", "c", 2, 0)]), {"c"})
        self.assertEqual(paths.trapped(points, [((1, 1), "a", 2, 0), ("a", "b", 2, 0), ("b", "c", 2, 0), ("c", (1, 2), 2, 0)]), set())

    @unittest.skipUnless(GAME.exists(), "needs the game")
    def test_every_original_tile_reads_back_exactly(self):
        data = paths.original_file(ROOT, paths.ARCHIVE).read_bytes()
        for t, (_, start, size) in paths.places(data).items():
            raw = paths.encode(paths.decode(data[start:start+size]))
            self.assertEqual(raw+bytes(size-len(raw)), data[start:start+size], t)


if __name__ == "__main__":
    unittest.main()
