from pathlib import Path
import sys
import tempfile
import unittest

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSPACE/"tools"))

from pe_prototype_patch import execute
from pe_terrain import BASE_PATHS, encoded, hash_bytes, register_terrain
from pe_terrain_engine import (
    ElevationSolver, Landmass, TerrainGenerator, TerrainProfile, TerrainSeamValidator,
)


class TerrainEngineTests(unittest.TestCase):
    def setUp(self):
        self.rails = [[(x, 0, 9), (x, 4, 9.2)] for x in range(5)]
        self.profile = TerrainProfile(.1, 4, .6, "grass")
        self.land = Landmass((("missing",)*4,)*4, ())

    def test_local_generation_preserves_seam_and_exact_anchors(self):
        a = ElevationSolver(self.rails, [4], 11, self.profile, pinned={2})
        b = ElevationSolver(self.rails, [4], 29, self.profile, pinned={2},
                            approved_heights={(1,2):9.15})
        self.assertEqual(a.row(2), b.row(2))
        self.assertEqual(a.row(1)[0], self.rails[1][0])
        self.assertEqual(b.row(1)[2][2], 9.15)
        self.assertNotEqual(a.row(3), b.row(3))
        g, h = TerrainGenerator(a, self.land), TerrainGenerator(b, self.land)
        west, east = h.chunk(0,2), g.chunk(2,4)
        self.assertEqual(east, TerrainGenerator(a, self.land).chunk(2,4))
        self.assertEqual(TerrainSeamValidator().validate(
            [west,east], {(i,j) for i in range(4) for j in range(4)})[0]["delta"], 0)
        with self.assertRaisesRegex(ValueError, "holes or duplicate"):
            TerrainSeamValidator().validate([west], {(i,j) for i in range(4) for j in range(4)})

    def test_water_and_protected_cells_are_excluded(self):
        def rect(x,y,u,v):
            return [(x,y),(u,y),(u,v),(x,v)]
        rows = [[(x,y,1) for y in range(3)] for x in range(4)]
        features = [
            {"role":"intended-land","polygon":rect(0,0,3,2)},
            {"role":"protected","polygon":rect(0,0,1,1)},
            {"role":"water","polygon":rect(1,1,2,2)},
            {"role":"unknown","polygon":rect(2.25,0,2.75,1)},
        ]
        land = Landmass.from_polygons(rows, features)
        self.assertEqual(land.states, (("protected","missing"),("missing","water"),("unknown","missing")))
        solver = ElevationSolver([(row[0],row[-1]) for row in rows], [2], 0, self.profile)
        self.assertEqual(set(TerrainGenerator(solver,land).chunk(0,3).cells), {(0,1),(1,0),(2,1)})

    def test_reuse_requires_full_span_matched_collision_and_seam_sockets(self):
        engine = TerrainGenerator(ElevationSolver(self.rails, [4], 11, self.profile), self.land)
        mesh = engine.chunk(0,2)
        triangles = [tuple(mesh.vertices[i] for i in f) for f in mesh.faces]
        source = {"render": triangles, "collision": triangles, "placement":{"id":31,"name":"fixture"}}
        self.assertEqual(engine.select_mode(mesh, [source])["mode"], "asset-reuse")
        for bad in (triangles[1:], [tuple((x,y,z-.2) for x,y,z in f) for f in triangles]):
            self.assertEqual(engine.select_mode(mesh, [{**source,"collision":bad}])["mode"], "procedural")


class TerrainPatchTests(unittest.TestCase):
    def test_package_activation_and_restoration_preserve_phase6_files(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            source, target = workspace/"game",workspace/"copy"
            stage = workspace/"analysis/package"
            stage.mkdir(parents=True)
            for root in (source,target):
                (root/"data").mkdir(parents=True)
            for path in BASE_PATHS:
                item = target/path
                item.parent.mkdir(exist_ok=True)
                item.write_bytes(path.encode("ascii"))
            before = (b"IMG DATA\\PE_PHASE6\\CORRIDOR.IMG\r\nIDE DATA\\PE_PHASE6\\CORRIDOR.IDE\r\n"
                      b"IPL DATA\\PE_PHASE6\\CORRIDOR.IPL\r\n")
            (target/"data/gta.dat").write_bytes(before)
            after = register_terrain(before)
            self.assertIn(b"IPL data\\pe_phase7\\terrain.ipl", after)
            self.assertNotIn(b"IPL DATA\\PE_PHASE6", after)
            payload = {"data/gta.dat":after, **{f"data/pe_phase7/terrain.{ext}":ext.encode("ascii")
                                               for ext in ("img","ide","ipl")}}
            files = []
            for path,data in payload.items():
                out = stage/"payload"/path
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(data)
                files.append({"path":path,"before":hash_bytes(before) if path=="data/gta.dat" else None,
                              "after":hash_bytes(data),"bytes":len(data)})
            backup = stage/"backup/data"
            backup.mkdir(parents=True)
            (backup/"gta.dat").write_bytes(before)
            evidence = encoded({"dependencies":[], "checksums":{
                path:hash_bytes((target/path).read_bytes()) for path in BASE_PATHS}})
            (stage/"baseline.json").write_bytes(evidence)
            manifest = encoded({"schema":3,"files":files,"evidence":{"baseline.json":hash_bytes(evidence)}})
            (stage/"manifest.json").write_bytes(manifest)
            ident = hash_bytes(manifest)
            self.assertTrue(execute(stage,target,source,terrain=True)["dry_run"])
            with self.assertRaisesRegex(ValueError, "explicitly approved"):
                execute(stage,target,source,"apply",terrain=True)
            execute(stage,target,source,"apply",ident,terrain=True)
            execute(stage,target,source,"apply",ident,terrain=True)
            self.assertEqual((target/"data/gta.dat").read_bytes(),after)
            execute(stage,target,source,"rollback",ident,terrain=True)
            self.assertEqual((target/"data/gta.dat").read_bytes(),before)
            self.assertTrue(all((target/p).read_bytes()==p.encode("ascii") for p in BASE_PATHS))
            self.assertFalse((target/"data/pe_phase7").exists())
            self.assertFalse((source/"data/gta.dat").exists())
