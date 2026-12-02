from math import dist, pi
from pathlib import Path
import sys
import tempfile
import unittest

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(WORKSPACE/"tools"))

from pe_prototype_patch import execute
from pe_road_build import PACKAGE_ROOT, BASE_PATHS
from pe_road_construction import (
    BridgeGenerator, JunctionGenerator, RoadCollisionValidator, RoadMeshGenerator,
    RoadSegmentPlacer, RoadTerrainIntegrator,
)
from pe_road_geometry import point_heights
from pe_terrain import encoded, hash_bytes, register_variant


class RoadConstructionTests(unittest.TestCase):
    def test_curved_variable_width_strip_has_pins_crown_and_sidewalks(self):
        g = RoadMeshGenerator()
        rows = g.sections([(0,0,0),(10,0,0),(22,3,0)],6,10,
                         elevation=[(0,1),(.36,1.25),(1,1.5)])
        self.assertAlmostEqual(dist(rows[0][0],rows[0][-1]),6)
        self.assertAlmostEqual(dist(rows[-1][0],rows[-1][-1]),10)
        self.assertAlmostEqual(min(abs(r[2][2]-1.25) for r in rows),0)
        mesh = g.build(rows,crown=.07,fade=5)
        k = len(rows)//2
        self.assertEqual(mesh.vertices[:5],rows[0])
        self.assertEqual(mesh.vertices[-5:],rows[-1])
        self.assertAlmostEqual(mesh.vertices[5*k+2][2]-rows[k][2][2],.07)
        self.assertEqual(RoadTerrainIntegrator().join(rows,[(r[0],r[-1]) for r in rows])["max_boundary_delta"],0)
        left,right = g.roadside(rows,1,.12,"sidewalk")
        self.assertEqual(left.vertices[2],rows[0][0])
        self.assertEqual(right.vertices[0],rows[0][-1])
        self.assertEqual(set(left.kinds),{"sidewalk"})

    def test_stock_assembly_rigid_yaw_and_connected_collision(self):
        g = RoadMeshGenerator()
        local = g.sections([(0,0,0),(5,0,.1)],4,4,max_step=5)
        vertices = g.build(local).triangles()
        asset = {"eligible":True,"key":"stock","name":"testroad","id":1,"render":vertices,"collision":vertices,
                 "sockets":[{"position":local[0][2],"direction":(-1,0),"width":4},
                            {"position":local[-1][2],"direction":(1,0),"width":4}]}
        routes = g.sections([(12,15,3),(12,20,3.1),(12,25,3.2)],4,4,max_step=5)
        placer = RoadSegmentPlacer()
        placements = placer.assemble(routes,[asset])
        self.assertEqual([(p["first"],p["last"]) for p in placements],[(0,1),(1,2)])
        self.assertAlmostEqual(placements[0]["yaw"],pi/2)
        self.assertEqual(placements[0]["position"],(12,15,3))
        self.assertIsNone(placer.assemble(routes,[{**asset,"collision":vertices[1:]}]))

    def test_junction_roundabout_and_level_separation(self):
        from pe_road_construction_view import examples
        fixtures = examples()
        outer = fixtures["Roundabout example"][0]
        self.assertEqual(list(point_heights(0,0,outer.triangles())),[])
        self.assertTrue(list(point_heights(9,0,outer.triangles())))
        for key in ("T-junction example","Four-way example"):
            surface = fixtures[key][0]
            RoadCollisionValidator().no_overlaps(surface.triangles())
            self.assertTrue(list(point_heights(0,0,surface.triangles())))
        with self.assertRaisesRegex(ValueError,"incompatible"):
            JunctionGenerator().build([(0,0,0),(8,0,0),(8,8,5),(0,8,0)])
        with self.assertRaises(ValueError):
            JunctionGenerator().build([(0,0,0),(8,8,0),(8,0,0),(0,8,0)])
        floor = fixtures["Bridge example"][1]
        rows = RoadMeshGenerator().sections([(-13,0,8),(13,0,8)],6,6)
        b = BridgeGenerator()
        _, info = b.build(rows,envelope=floor.triangles(),span_limit=30,clearance=5,depth=1)
        self.assertAlmostEqual(info["min_clearance"],7)
        _, partial = b.build(rows,envelope=floor.triangles()[:1],span_limit=30,clearance=5,depth=1)
        self.assertIn("design only",partial["status"])
        with self.assertRaisesRegex(ValueError,"clearance"):
            b.build(rows,envelope=floor.triangles(),span_limit=30,clearance=8,depth=1)
        with self.assertRaisesRegex(ValueError,"span"):
            b.build(rows,envelope=floor.triangles(),span_limit=18,clearance=5,depth=1)

    def test_collision_validator_rejects_overlap_and_unsupported_surface(self):
        generator = RoadMeshGenerator()
        mesh = generator.build(generator.sections([(0,0,0),(5,0,0)],4,4))
        triangles = mesh.triangles()
        with self.assertRaisesRegex(ValueError,"overlap"):
            RoadCollisionValidator().coverage(mesh,[triangles+[triangles[0]],triangles])
        with self.assertRaisesRegex(ValueError,"gap"):
            RoadCollisionValidator().coverage(mesh,[triangles,triangles[1:]])

    def test_overlapping_fit_tolerances_cannot_hide_a_step_between_modules(self):
        generator = RoadMeshGenerator()
        local = generator.sections([(0,0,0),(5,0,.2)],4,4,max_step=5)
        skew = [tuple((x,y,z+((-.024,.024)[i] if j!=2 else 0))
                      for j,(x,y,z) in enumerate(row)) for i,row in enumerate(local)]
        triangle = generator.build(skew).triangles()
        sockets = [{"position":local[0][2],"direction":(-1,0),"width":4},
                   {"position":local[-1][2],"direction":(1,0),"width":4}]
        broken = {"eligible":True,"key":"broken","name":"broken","id":1,
                  "sockets":sockets,"render":triangle,"collision":triangle}
        route = generator.sections([(0,0,0),(5,0,.2),(10,0,.4)],4,4,max_step=5)
        self.assertIsNone(RoadSegmentPlacer().assemble(route,[broken]))
        clean = generator.build(local).triangles()
        # Render connects flush. Only the collision of the next module steps at the seam.
        next_clean = [tuple((x+5,y,z+.2) for x,y,z in f) for f in clean]
        next_high = [tuple((x,y,z+.03) for x,y,z in f) for f in next_clean]
        self.assertFalse(RoadCollisionValidator().seam_matches(
            route[1],[clean,clean],[next_clean,next_high]))

    def test_crossfall_limit_is_independent_of_longitudinal_grade(self):
        generator = RoadMeshGenerator()
        rows = generator.sections([(0,0,0),(10,0,0)],4,4)
        excessive = [tuple((x,y,y) for x,y,_ in row) for row in rows]
        with self.assertRaisesRegex(ValueError,"crossfall"):
            RoadCollisionValidator().profile(excessive,max_grade=.08,max_turn=18)
        report = RoadCollisionValidator().profile(rows,max_grade=.08,max_turn=18)
        self.assertEqual((report["max_crossfall"],report["max_wheel_track_grade"]),(0,0))


class RoadPackageTests(unittest.TestCase):
    def test_modular_patch_reversible_and_checks_phase6_files(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            stage = workspace/"analysis/staging"
            stage.mkdir(parents=True)
            original,target = workspace/"game",workspace/"trial"
            for root in (original,target):
                (root/"data").mkdir(parents=True)
            for p in BASE_PATHS:
                data = target/p
                data.parent.mkdir(exist_ok=True)
                data.write_bytes(p.encode("ascii"))
            before = (b"IMG DATA\\PE_PHASE6\\CORRIDOR.IMG\r\nIDE DATA\\PE_PHASE6\\CORRIDOR.IDE\r\n"
                      b"IPL DATA\\PE_PHASE6\\CORRIDOR.IPL\r\n")
            (target/"data/gta.dat").write_bytes(before)
            after = register_variant(before,PACKAGE_ROOT,"road",generated=False)
            self.assertEqual(after.splitlines()[:2],before.splitlines()[:2])
            files = {"data/gta.dat":after,"data/pe_phase8/road.ipl":b"fixture modular placement"}
            records = []
            for p,value in files.items():
                item = stage/"payload"/p
                item.parent.mkdir(parents=True,exist_ok=True)
                item.write_bytes(value)
                records.append({"path":p,"before":hash_bytes(before) if p=="data/gta.dat" else None,
                                "after":hash_bytes(value),"bytes":len(value)})
            backup = stage/"backup/data"
            backup.mkdir(parents=True)
            (backup/"gta.dat").write_bytes(before)
            checks = encoded({"dependencies":[],"checksums":{
                p:hash_bytes((target/p).read_bytes()) for p in BASE_PATHS}})
            (stage/"baseline.json").write_bytes(checks)
            manifest = encoded({"schema":5,"files":records,"evidence":{"baseline.json":hash_bytes(checks)}})
            (stage/"manifest.json").write_bytes(manifest)
            digest = hash_bytes(manifest)
            self.assertTrue(execute(stage,target,original,road=True)["dry_run"])
            with self.assertRaisesRegex(ValueError,"explicitly approved"):
                execute(stage,target,original,"apply",road=True)
            dep = target/BASE_PATHS[0]
            dep.write_bytes(b"dirty")
            with self.assertRaisesRegex(ValueError,"Phase 6 files"):
                execute(stage,target,original,"apply",digest,road=True,approved_target=target)
            dep.write_bytes(BASE_PATHS[0].encode("ascii"))
            execute(stage,target,original,"apply",digest,road=True,approved_target=target)
            execute(stage,target,original,"apply",digest,road=True,approved_target=target)
            self.assertEqual((target/"data/gta.dat").read_bytes(),after)
            execute(stage,target,original,"rollback",digest,road=True,approved_target=target)
            self.assertEqual((target/"data/gta.dat").read_bytes(),before)
            self.assertFalse((target/PACKAGE_ROOT).exists())
