"""The road tools on small made-up ground: tile swapping, cutting, junctions and the guard."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_tile_release as swap_tools  # noqa: E402
from pe_prototype_formats import dff, img  # noqa: E402
from pe_region_release import collision  # noqa: E402
from pe_road_cut import Ground, Pull, cut, kerb_faces  # noqa: E402
from pe_road_mesh import meshed  # noqa: E402
from pe_road_net import Net, corners  # noqa: E402
from pe_terrain_guard import compare  # noqa: E402
from pe_terrain_join import fit_terrain, triangulate_loops  # noqa: E402

TYPES = {"street": {"half": 5, "side": "pave", "grade": .09, "surface": "street"}, "track": {"half": 4, "side": None, "grade": .19, "surface": "track"}}


def field(height, size=12.5, n=20):
    """Square ground of 2*n*n triangles round the origin, as a region plan."""
    at = lambda i, j: j*(n+1)+i
    points = [((i-n/2)*size, (j-n/2)*size, round(height((i-n/2)*size, (j-n/2)*size)*128)/128, "grid") for j in range(n+1) for i in range(n+1)]
    triangles = [t for j in range(n) for i in range(n) for t in ((at(i, j), at(i+1, j), at(i+1, j+1)), (at(i, j), at(i+1, j+1), at(i, j+1)))]
    return dict(points=points, triangles=triangles, cover=["grass"]*len(triangles), stacks=[("grass",)]*len(triangles), weights=[{"grass": 1.}]*len(points))


def build(height, lines):
    net = Net(dict(box=[-999, -999, 999, 999], kinds={}, add={n: dict(points=p, type=t) for n, (p, t) in lines.items()}), {})
    net.finish(TYPES)
    corners(net, TYPES)
    plan = field(height)
    ground = Ground(plan)
    mesh = meshed(net, TYPES, lambda x, y: ground.under(x, y)[0])
    new, changed, faces, moved = cut(plan, ground, mesh, Pull(mesh.rim, ground))
    pieces = [r if isinstance(r, tuple) else new["triangles"][n] for n in range(len(plan["triangles"])) for r in changed.get(n, [n])]
    solid = lambda fs: [(f[0], f[2], f[1]) for f in fs]
    model = lambda fs: {"m": dict(draw=fs, far=fs, solid=solid(fs))}
    old_faces = [tuple(plan["points"][i][:3] for i in t) for t in plan["triangles"]]
    new_faces = [tuple(new["points"][i][:3] for i in t) for t in pieces]
    road = [tuple((p[0], p[1], round((p[2]+u)*128)/128) for p, u in zip(f["p"], f["lift"])) for f in faces]
    return mesh, model(old_faces), model(new_faces), model(road)


CROSS = {"a": ([(-90, 3), (0, 0)], "street"), "b": ([(0, 0), (92, -4)], "street"), "c": ([(0, 0), (5, 88)], "street"), "d": ([(0, 0), (-30, -80)], "track")}
HILL = lambda x, y: 6+3*(x/60)**2/(1+(x/60)**2)+.02*y


class Roads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh, cls.old, cls.new, cls.road = build(HILL, CROSS)

    def failed(self, new=None, road=None, rim=None):
        return [t for t, good, _ in compare(self.old, new or self.new, road or self.road, rim or self.mesh.rim) if not good]

    def test_a_junction_with_a_track_is_clean(self):
        self.assertFalse(self.mesh.twice or self.mesh.failed or self.mesh.steep)
        self.assertEqual(self.failed(), [])

    def test_every_street_edge_has_a_kerb_facing_the_road(self):
        faces = kerb_faces(self.mesh)
        self.assertGreater(len(faces), 100)
        self.assertTrue(all(abs(max(p[2] for p in f["p"])-min(p[2] for p in f["p"])) <= .16+.12*8 for f in faces))

    def test_guard_catches_moved_ground_far_away(self):
        faces = list(self.new["m"]["draw"])
        k = next(k for k, f in enumerate(faces) if all(p[0] > 90 and p[1] > 90 for p in f))
        faces[k] = tuple((p[0], p[1], p[2]+1) for p in faces[k])
        found = self.failed(new={"m": dict(draw=faces, far=faces, solid=[(f[0], f[2], f[1]) for f in faces])})
        self.assertIn("ground beyond 40 units from a road is identical", found)
        self.assertIn("no cracks in the ground", found)

    def test_guard_catches_a_hole_a_step_and_wrong_collision(self):
        faces = self.new["m"]["draw"]
        big = max(range(len(faces)), key=lambda k: abs((faces[k][1][0]-faces[k][0][0])*(faces[k][2][1]-faces[k][0][1])-(faces[k][1][1]-faces[k][0][1])*(faces[k][2][0]-faces[k][0][0])))
        less = faces[:big]+faces[big+1:]
        self.assertIn("no holes between road and ground", self.failed(new={"m": dict(draw=less, far=less, solid=[(f[0], f[2], f[1]) for f in less])}))
        self.assertIn("collision matches what is drawn", self.failed(new={"m": dict(self.new["m"], solid=self.new["m"]["solid"][1:])}))
        raised = [tuple((*p[:2], p[2]+.5) for p in e) for e in self.mesh.rim]
        self.assertIn("road and ground meet without a step", self.failed(rim=raised))

    def test_guard_catches_road_over_ground(self):
        found = self.failed(new=self.old)
        self.assertIn("one surface at every place", found)

    def test_level_ground_stays_level(self):
        _, old, new, road = build(lambda x, y: 5., CROSS)
        for faces in (new["m"]["draw"], road["m"]["draw"]):  # nothing but the pavement's kerb height
            heights = [p[2] for f in faces for p in f]
            self.assertGreaterEqual(min(heights), 5.)
            self.assertLessEqual(max(heights), 5.16)


class Cutting(unittest.TestCase):
    def test_a_boundary_may_touch_itself(self):
        a, b, c, d, e = (0, 0, 0), (100, 0, 0), (100, 100, 0), (200, 100, 0), (200, 200, 0)
        faces = triangulate_loops({(a, b), (b, c), (c, a), (c, d), (d, e), (e, c)})
        self.assertEqual(len(faces), 2)

    def test_open_boundaries_are_refused(self):
        with self.assertRaises(ValueError):
            triangulate_loops({((0, 0, 0), (9, 0, 0)), ((9, 0, 0), (9, 9, 0))})

    def test_area_is_kept(self):
        size = lambda fs: sum((f[1][0]-f[0][0])*(f[2][1]-f[0][1])-(f[1][1]-f[0][1])*(f[2][0]-f[0][0]) for f in fs)/2
        ground = [((0., 0., 0.), (50., 0., 0.), (50., 50., 0.)), ((0., 0., 0.), (50., 50., 0.), (0., 50., 0.))]
        road = [((10., 20., 1.), (40., 20., 1.), (40., 30., 1.)), ((10., 20., 1.), (40., 30., 1.), (10., 30., 1.))]
        ground = [f for f in ground]
        kept, refined = fit_terrain(ground, [((-5., 20., 1.), (60., 20., 1.), (60., 30., 1.)), ((-5., 20., 1.), (60., 30., 1.), (-5., 30., 1.))])
        self.assertAlmostEqual(size([f for k in kept for f in k]), 2500-500, delta=.5)
        self.assertTrue(road and refined)


class Tiles(unittest.TestCase):
    def tile(self, name, ident, z):
        v, f = [(0., 0., z), (8., 0., z), (0., 8., z)], [(0, 1, 2)]
        make = lambda label: dff(v, f, [(0., 0.)]*3, "grass", label)
        return dict(dff=make(name), lod_dff=make("lod"+name), col=collision(v, f, [9], name, ident))

    def archive(self, *tiles):
        rows = [r for n, t in tiles for r in ((n+".dff", t["dff"]), ("lod"+n+".dff", t["lod_dff"]))]
        return img([*rows, ("all.col", b"".join(t["col"] for _, t in tiles))])

    def test_swap_changes_only_the_chosen_tile(self):
        one, two, new = self.tile("one", 5, 0.), self.tile("two", 6, 0.), self.tile("two", 6, 3.)
        before, after = self.archive(("one", one), ("two", two)), None
        after = swap_tools.swap(before, {"two": new})
        a, b = swap_tools.members(before), swap_tools.members(after)
        self.assertEqual(list(a), list(b))
        self.assertEqual((a["one.dff"], a["lodone.dff"]), (b["one.dff"], b["lodone.dff"]))
        self.assertEqual([r == s for r, s in zip(swap_tools.records(a["all.col"]), swap_tools.records(b["all.col"]))], [True, False])
        self.assertEqual(swap_tools.swap(after, {"two": two}), before)

    def test_swap_refuses_another_number_or_a_missing_tile(self):
        one = self.tile("one", 5, 0.)
        with self.assertRaises(ValueError):
            swap_tools.swap(self.archive(("one", one)), {"one": self.tile("one", 7, 1.)})
        with self.assertRaises(ValueError):
            swap_tools.swap(self.archive(("one", one)), {"two": self.tile("two", 6, 1.)})



class EdgeHeight(unittest.TestCase):
    def test_a_ground_point_on_the_road_edge_takes_the_road_height(self):
        pull = Pull([((0, 0, 5.), (30, 0, 8.))], Ground(field(lambda x, y: 0.)))
        self.assertAlmostEqual(6.5, pull.on_edge(15, .01))
        self.assertIsNone(pull.on_edge(15, .5))


if __name__ == "__main__":
    unittest.main()
