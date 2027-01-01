"""The game's pause map: only what stands, each road by its kind, grey only over the removed regions, and no borders between images."""
from array import array
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_atlas_map as atlas  # noqa: E402
import pe_map_install as install  # noqa: E402
from pe_world_radar import sample  # noqa: E402

N, C = atlas.N, atlas.C
LOOK = atlas.style()
HIGHWAY, STREET, DEEP, HOUSE = (atlas.rgb(c) for c in (LOOK["roads"]["highway"][0], LOOK["roads"]["street"][0], LOOK["water"]["deep"], LOOK["house"]["colour"]))


def land(kinds, high=lambda i, j, a, b: 10., green=1):
    """A made-up world: kinds(i, j, u, v) gives the surface of a pixel."""
    def seen(i, j):
        k = bytes(kinds(i, j, u, v) for v in range(N) for u in range(N))
        wet = bytes(sum(k[(b*4+d)*N+a*4+c] == atlas.WATER for c in range(4) for d in range(4)) for b in range(C) for a in range(C))
        return k, array("f", [high(i, j, a, b) for b in range(C) for a in range(C)]), wet, bytes(3*C*C), bytes([1])*(C*C), bytes([green])*(C*C)
    return seen


def drawn(seen, lines=(), at=(0, 0), removed=(), rails=(), tunnels=(), look="forest"):
    green = [atlas.LAND.index(look)]*(N*N)
    with mock.patch.object(atlas, "seen", seen), mock.patch.object(atlas, "ink", lambda t: green), mock.patch.object(atlas, "waiting", lambda x, y: any(a <= x < b for a, b in removed)):
        return atlas.compose((at, lines, rails, tunnels))[1]


def close(a, b, off=14):
    return max(abs(p-q) for p, q in zip(a, b)) <= off


class AtlasMap(unittest.TestCase):
    def test_a_road_takes_the_colour_of_its_line_and_none_is_drawn_where_the_game_has_none(self):
        world = land(lambda i, j, u, v: atlas.ROAD if 60 <= v < 68 or 160 <= v < 168 else atlas.NATURAL)
        line = lambda v: [(0, 500-v/atlas.PX), (500, 500-v/atlas.PX)]
        data = drawn(world, [(0, line(64)), (3, line(164)), (3, line(220))])
        self.assertTrue(close(sample(data, 100, 64), HIGHWAY))
        self.assertTrue(close(sample(data, 100, 164), STREET))
        self.assertTrue(close(sample(data, 100, 220), atlas.rgb(LOOK["land"]["forest"])))  # a line without a road in the game

    def test_road_surface_without_a_line_is_paving(self):
        data = drawn(land(lambda i, j, u, v: atlas.ROAD if u < 128 else atlas.NATURAL))
        self.assertTrue(close(sample(data, 60, 60), atlas.rgb(LOOK["land"]["paving"])))

    def test_water_is_deep_far_out_and_shallow_at_the_shore(self):
        data = drawn(land(lambda i, j, u, v: atlas.NATURAL if i < 0 else atlas.WATER))
        self.assertTrue(close(sample(data, 250, 120), DEEP, 8))
        self.assertGreater(sample(data, 2, 120)[1], DEEP[1]+20)
        self.assertEqual(len(drawn(land(lambda *q: atlas.WATER))), 32768)

    def test_only_removed_regions_lose_their_colour(self):
        world = land(lambda i, j, u, v: atlas.NATURAL)
        plain, half = drawn(world), drawn(world, removed=[(250, 9e9)])
        vivid = lambda c: max(c)-min(c)
        self.assertEqual([sample(plain, u, 90) for u in range(0, 70)], [sample(half, u, 90) for u in range(0, 70)])
        self.assertLess(vivid(sample(half, 240, 90)), .55*vivid(sample(plain, 240, 90)))

    def test_snow_is_only_drawn_where_the_game_has_it(self):
        kinds = lambda *q: atlas.NATURAL
        self.assertTrue(close(sample(drawn(land(kinds, green=0), look="snow"), 90, 90), atlas.rgb(LOOK["land"]["snow"])))
        self.assertTrue(close(sample(drawn(land(kinds), look="snow"), 90, 90), atlas.rgb(LOOK["land"]["forest"])))

    def test_a_tunnel_is_dashed_over_the_water(self):
        dashes = atlas.dashes([(0, 250), (500, 250)])
        data = drawn(land(lambda *q: atlas.WATER if q[3] > 2 else atlas.NATURAL), tunnels=[(0, d) for d in dashes])
        row = [sample(data, u, 128)[0] > 150 for u in range(0, N, 2)]
        self.assertGreater(sum(row), .4*len(row))
        self.assertLess(sum(row), .85*len(row))

    def test_every_smaller_size_shows_the_whole_picture(self):
        rows = [b"\xc8\x32\x32"*128+b"\x32\x32\xc8"*128]*256
        _, (sizes, little) = atlas.chain((7, atlas.dxt(rows)))
        self.assertEqual([len(s) for s in sizes], [8192, 2048, 512, 128, 32, 8, 8, 8])
        self.assertEqual((len(little), len(little[0])), (32, 96))
        self.assertTrue(close(tuple(little[9][3*4:3*5]), (200, 50, 50)) and close(tuple(little[9][3*27:3*28]), (50, 50, 200)))
        self.assertTrue(close(tuple(atlas.pixels(sizes[1], 64)[5][:3]), (200, 50, 50)))

    def test_a_thin_highway_stays_in_sight_when_small(self):
        green, yellow = bytes((80, 130, 70)), bytes(atlas.rgb(LOOK["road"]["highway"]["colour"]) if "road" in LOOK else (247, 196, 71))
        rows = [green*120+yellow*8+green*128]*256
        _, (_, little) = atlas.chain((7, atlas.dxt(rows)))
        self.assertTrue(close(tuple(little[9][3*15:3*16]), tuple(yellow)))
        thin = [green*120+yellow*2+green*134]*256
        _, (_, little) = atlas.chain((7, atlas.dxt(thin)))
        self.assertGreater(little[9][3*15], 80+(yellow[0]-80)*.3)

    def test_the_archive_holds_all_sizes_and_goes_back(self):
        from pe_artwork import texture
        import pe_map_install as install
        head = lambda n: bytes(24)+(9).to_bytes(4, "little")+(0x1102).to_bytes(4, "little")+n.ljust(32, b"\0")+bytes(48)
        def txd(*parts):
            inner = (1).to_bytes(4, "little")+(4).to_bytes(4, "little")+bytes(4)+bytes(4)+b"".join(parts)
            return (0x16).to_bytes(4, "little")+len(inner).to_bytes(4, "little")+bytes(4)+inner
        entries = [txd(texture(head(b"radar%02d" % k), 256, 256, [bytes([k])*32768])) for k in range(3)]
        old = install.packed([(f"radar{k:02}.txd", d) for k, d in enumerate(entries)])
        sizes = {k: [bytes([9-k])*max(8, (n >> s)**2//2) for s in range(n.bit_length())] for k, n in enumerate((256, 32, 256))}
        new = install.archive(old, sizes)
        self.assertEqual(install.sizes_in(new), sizes)
        self.assertEqual(install.images(old, [0, 2]), {0: bytes(32768), 2: bytes([2])*32768})
        self.assertEqual(install.sizes_in(install.archive(old, {2: sizes[2]})), {2: sizes[2]})  # the open sea is left out

    def test_the_script_changes_only_what_it_should(self):
        import pe_map_install as install
        changes = install.changes((66, 125, 165))
        near, far = changes[0x57765F], changes[0x57798E]
        self.assertEqual((len(near), len(far)), (0x5776A1-0x57765F, 0x5779D0-0x57798E))
        own = sorted((a, len(b)) for a, b in install.additions().items() if a not in install.HOOKS)
        self.assertTrue(all(a+n <= b for (a, n), (b, _) in zip(own, own[1:])) and sum(own[-1]) <= install.ROOM+870)
        self.assertEqual({len(changes[a]) for a in install.HOOKS}, {5})
        data = install.script((66, 125, 165))
        self.assertEqual(sum(len(b) for b in changes.values()), sum(n for _, n in install.writes(changes)))
        self.assertTrue(data.endswith(b"\x93\x0a"))

    def test_mountains_are_no_houses(self):
        self.assertTrue(atlas.NO_HOUSE.search("chettest061"))
        self.assertFalse(atlas.NO_HOUSE.search("farmhouse"))

    def test_water_stays_blue_in_a_removed_region(self):
        world = land(lambda *q: atlas.WATER)
        self.assertEqual(drawn(world), drawn(world, removed=[(-9e9, 9e9)]))

    def test_hills_are_lit_from_the_north_west(self):
        world = land(lambda *q: atlas.NATURAL, lambda i, j, a, b: abs((i*C+a)-32)*-6.+500)  # a ridge from north to south
        data = drawn(world)
        self.assertGreater(sum(sample(data, 60, 128)), sum(sample(data, 200, 128))+30)

    def test_images_meet_without_a_border(self):
        import math
        def kinds(i, j, u, v):
            x, y = i*N+u, -j*N+v
            return atlas.WATER if y > 150+20*math.sin(x/30) else atlas.HOUSE if 240 < x < 270 and 40 < y < 60 else atlas.NATURAL
        world = land(kinds, lambda i, j, a, b: 40*math.sin((i*C+a)/9)+30*math.cos((-j*C+b)/7))
        west, east = drawn(world), drawn(world, at=(1, 0))
        step = [max(abs(p-q) for p, q in zip(sample(west, 255, v), sample(east, 0, v))) for v in range(0, N, 3)]
        inner = [max(abs(p-q) for p, q in zip(sample(west, 251, v), sample(west, 252, v))) for v in range(0, N, 3)]
        self.assertLessEqual(sum(step), 1.6*sum(inner)+60)

    def test_planned_buildings_are_no_houses(self):
        import gzip, json, tempfile
        with tempfile.TemporaryDirectory() as folder:
            row = lambda cat, state, name: [cat, state, 0, name, *[0]*8]
            things = dict(names=["Stands", "ours", "planned", "tree"], buildings=6, rows=[row(0, 0, 0), row(1, 1, 1), row(0, 2, 2), row(6, 0, 3)])
            (Path(folder)/"things.json.gz").write_bytes(gzip.compress(json.dumps(things).encode()))
            with mock.patch.object(atlas, "STORE", Path(folder)):
                self.assertEqual(atlas.house_names(), {"stands", "ours"})

    def test_a_line_reaches_every_image_it_touches(self):
        got = atlas.by_tile([(3, [(100, 100), (1200, 100)])])
        self.assertTrue({(0, 0), (1, 0), (2, 0)} <= set(got))
        self.assertNotIn((4, 0), got)


if __name__ == "__main__":
    unittest.main()
