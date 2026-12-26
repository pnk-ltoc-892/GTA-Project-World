"""Tests for region terrain: triangulation, collision records, colours and the baseline refresh."""
from pathlib import Path
from random import Random
from unittest.mock import patch
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))

from pe_construction_trial import refresh_baseline
from pe_delaunay import triangulate
from pe_prototype_formats import dff
from pe_region_map import rows, with_proposed
from pe_region_release import collision
from pe_region_surfaces import Bins, exposed_edges, ground_sheet
from pe_road_geometry import col_triangles, render_triangles
from pe_region_terrain import without_decks
from pe_water_plan import cover, without
from pe_water_release import extended, rectangles
from types import SimpleNamespace

SQUARE = [((0, 0, 1), (30, 0, 1), (30, 30, 1)), ((0, 0, 1), (30, 30, 1), (0, 30, 1))]


class RegionTerrainTests(unittest.TestCase):
    def test_triangulation_covers_the_hull_once(self):
        r = Random(4)
        points = [(0, 0), (100, 0), (100, 100), (0, 100)]+[(r.uniform(1, 99), r.uniform(1, 99)) for _ in range(300)]
        area = 0
        edges = set()
        for a, b, c in triangulate(points):
            twice = (points[b][0]-points[a][0])*(points[c][1]-points[a][1])-(points[b][1]-points[a][1])*(points[c][0]-points[a][0])
            self.assertGreater(twice, 0)
            area += twice/2
            for e in ((a, b), (b, c), (c, a)):
                self.assertNotIn(e, edges)
                edges.add(e)
        self.assertAlmostEqual(area, 10000, delta=60)

    def test_added_water_keeps_existing_pieces_and_rejects_overlap(self):
        corner = "{} {} 0.0 0.0 0.0 0.0 0.0"
        old = ("processed\r\n"+"    ".join(corner.format(*p) for p in ((0., 0.), (40., 0.), (0., 40.), (40., 40.)))+"  1").encode()
        new = extended(old, [[40, 0, 80, 40]])
        self.assertTrue(new.startswith(old+b"\r\n"))
        self.assertEqual(rectangles(new), [(0, 0, 40, 40), (40, 0, 80, 40)])
        for bad in ([20, 0, 60, 40], [41, 0, 80, 40], [80, 0, 40, 40]):
            with self.assertRaises(ValueError):
                extended(old, [bad])

    def test_planned_water_covers_every_cell_once_and_avoids_existing_water(self):
        need = {(i, j) for i in range(12) for j in range(9) if (i-j) % 7 < 4}
        allowed = {(i, j) for i in range(12) for j in range(9)}-{(5, 5)}
        cells = [(i, j) for a, b, c, d in cover(need-{(5, 5)}, allowed) for i in range(a, c) for j in range(b, d)]
        self.assertEqual(len(cells), len(set(cells)))
        self.assertLessEqual(need-{(5, 5)}, set(cells))
        self.assertNotIn((5, 5), cells)
        parts = without((0, 0, 40, 40), [(12, 8, 28, 60), (0, 0, 4, 4)])
        self.assertEqual(sum((c-a)*(d-b) for a, b, c, d in parts), 1600-16*32-16)
        self.assertFalse(any(a < 28 and c > 12 and d > 8 for a, b, c, d in parts))

    def test_bridge_decks_are_ignored_only_near_their_landing(self):
        high = [tuple((x, y, z+20) for x, y, z in f) for f in SQUARE]
        far = [tuple((x+500, y, z) for x, y, z in f) for f in high]
        kept = without_decks([(1, "road", "bridge", SQUARE+high+far)], [(15, 15, 21, 60)])
        self.assertEqual(kept[0][3], SQUARE+far)

    def test_every_region_is_tracked(self):
        status = json.loads((ROOT/"config/region_status.json").read_text("utf-8"))
        regions = json.loads((ROOT/"config/regions.json").read_text("utf-8"))
        self.assertLessEqual(set(regions), {r["region"] for r in status})
        self.assertEqual(len({r["number"] for r in status}), len(status))
        regions = with_proposed(status, regions)
        table = rows(status, regions, dict.fromkeys(regions, 1.))
        self.assertEqual(len(table), len(status)+2)
        self.assertEqual({line.count("|") for line in table}, {11})

    def test_inner_gaps_drop_bridges_and_objects(self):
        from pe_inner_gaps import natural, pieces, without_raised
        high = [tuple((x, y, z+20) for x, y, z in f) for f in SQUARE]
        low = min(p[2] for f in SQUARE for p in f)
        cells = {(1, i, j): low for i in range(-1, 3) for j in range(-1, 3)}
        ground, decks = without_raised([(1, "road", "bridge", SQUARE+high), (2, "other", "shed", SQUARE)], cells, {2})
        self.assertEqual([m[3] for m in ground], [SQUARE])
        self.assertEqual(decks, high)
        self.assertEqual([len(q) for q in pieces({(0, 0), (0, 1), (5, 5)})], [2, 1])
        self.assertTrue(natural("desgreengrass") and not natural("grass_road") and not natural("ws_rooftarmac1"))

    def test_buried_walls_are_cut_above_water(self):
        from pe_inner_gaps import without_buried
        wall = ((0, 0, -20), (10, 0, -20), (10, 5, 20))
        deep = ((0, 0, -20), (10, 0, -20), (10, 5, -5))
        models = [(1, "terrain", "cliff", [wall, deep]), (2, "road", "ramp", [wall]), ("built:x", "terrain", "x", [wall])]
        cliff, ramp, built = (m[3] for m in without_buried(models, lambda x, y: True))
        self.assertEqual(min(p[2] for f in cliff for p in f), 1.5)
        self.assertEqual(max(p[2] for f in cliff for p in f), 20)
        self.assertEqual((ramp, built), ([wall], [wall]))
        self.assertEqual(without_buried(models, lambda x, y: False)[0][3], [wall, deep])

    def test_seabed_is_dropped_only_under_wanted_land(self):
        from pe_inner_gaps import without_seabed
        bed = ((0, 0, -9), (9, 0, -9), (9, 9, 3))
        models = [(1, "terrain", "seabed_lc1", [bed]), (2, "terrain", "hill", [bed])]
        self.assertEqual([len(m[3]) for m in without_seabed(models, lambda x, y: True)], [0, 1])
        self.assertEqual([len(m[3]) for m in without_seabed(models, lambda x, y: False)], [1, 1])

    def test_channels_open_water_hidden_by_roads(self):
        from pe_region_terrain import in_channel
        channel = [[0, 0, 100, 0, 10]]
        self.assertTrue(in_channel(channel, 50, 9))
        self.assertFalse(in_channel(channel, 50, 11))
        self.assertFalse(in_channel(channel, 111, 0))

    def test_shoreline_is_closed_and_evenly_spaced(self):
        from pe_hill_region import contour, spaced
        value = {(i, j): float(3 <= i <= 6 and 3 <= j <= 6) for i in range(10) for j in range(10)}
        lines = contour(value, value)
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0][0], lines[0][-1])
        self.assertEqual([p[0] for p in spaced([(0, 0), (4, 0), (10, 0)], 3)], [0, 3, 6, 9])

    def test_slivers_become_banks_but_not_walls(self):
        from pe_hill_region import Hills
        hills = Hills.__new__(Hills)
        hills.x = hills.y = 0
        hills.step, hills.domain, hills.roads = 12.5, set(), {7}
        rising = lambda z: ((100, 100, 0), (108, 100, 0), (108, 108, z))
        hills.owners = {p[:2]: 1 for p in rising(0)}
        self.assertTrue(hills.fills(rising(2), 105, 103))
        self.assertTrue(hills.fills(rising(8), 105, 103))
        self.assertFalse(hills.fills(rising(20), 105, 103))
        hills.owners = {p[:2]: 7 for p in rising(0)}
        self.assertTrue(hills.fills(rising(20), 105, 103))
        self.assertFalse(hills.fills(rising(60), 105, 103))

    def test_textures_cut_short_are_not_used_for_ground(self):
        from pe_texture_color import fades_badly
        same = (80., 90., 60.)
        self.assertFalse(fades_badly([same], 256))
        self.assertFalse(fades_badly([same]*9, 256))
        self.assertTrue(fades_badly([same]*4, 256))
        self.assertTrue(fades_badly([same]*3+[(0., 0., 0.)]*6, 256))

    def test_exposed_edges_ignore_shared_and_abutting_sides(self):
        beside = [tuple((x+30, y, z) for x, y, z in f) for f in SQUARE]
        models = [(1, "terrain", "a", SQUARE), (2, "terrain", "b", beside)]
        bins = Bins()
        for pid, _, _, faces in models:
            for f in faces:
                bins.add(f, pid)
        found = exposed_edges(models, bins)
        self.assertEqual(len(found), 6)
        self.assertFalse(any(a[0] == b[0] == 30 for a, b, _, _ in found))

    def test_ground_is_recognised_by_shape(self):
        self.assertTrue(ground_sheet(SQUARE))
        trunk = [((0, 0, 0), (1, 0, 0), (1, 0, 20)), ((0, 0, 0), (40, 0, 20), (40, 1, 20))]
        self.assertFalse(ground_sheet(trunk))

    def test_collision_and_colours_round_trip(self):
        points = [(0, 0, 0), (10, 0, .5), (10, 10, 1), (0, 10, 2)]
        faces = [(0, 1, 2), (0, 2, 3)]
        solid = col_triangles(collision(points, faces, [9, 33], "tile", 64412), 0, "tile")
        self.assertEqual(solid, [((0, 0, 0), (10, 10, 1), (10, 0, .5)), ((0, 0, 0), (0, 10, 2), (10, 10, 1))])
        day, night = [(100, 101, 102, 255)]*4, [(10, 11, 12, 255)]*4
        raw = dff(points, faces, [(0, 0)]*4, ("a", "b"), "tile", face_materials=[0, 1], colors=(day, night))
        self.assertEqual(len(render_triangles(raw)), 2)
        self.assertEqual(raw.count(bytes(day[0])*4), 1)
        self.assertEqual(raw.count(bytes(night[0])*4), 1)
        with self.assertRaises(ValueError):
            collision([(0, 0, 0), (300, 0, 0), (0, 9, 0)], [(0, 1, 2)], [9], "tile", 1)

    def test_baseline_refresh_records_an_install_but_catches_other_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root/"working"
            (target/"data").mkdir(parents=True)
            for name in ("gta.dat", "other.ide"):
                (target/"data"/name).write_bytes(b"old")
            from pe_baseline_verify import update_working_copy_baseline
            base = root/"baseline.json"
            update_working_copy_baseline(root, target, "0"*64, ["data/gta.dat", "data/other.ide"], base)
            (target/"data/gta.dat").write_bytes(b"new release")
            package = SimpleNamespace(checksum="a"*64, manifest=dict(files=[dict(path="data/gta.dat")]))
            with patch("pe_construction_trial.verified_package", return_value=package):
                self.assertEqual(refresh_baseline(root, target, root, "a"*64, base)["verified"], 2)
                self.assertEqual(json.loads(base.read_text())["active_manifest_sha256"], "a"*64)
                (target/"data/other.ide").write_bytes(b"tampered")
                with self.assertRaises(ValueError):
                    refresh_baseline(root, target, root, "a"*64, base)


if __name__ == "__main__":
    unittest.main()
