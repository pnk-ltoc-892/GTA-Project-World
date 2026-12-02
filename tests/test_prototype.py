from contextlib import ExitStack, contextmanager
from hashlib import sha256
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(WORKSPACE/"tools"))
import pe_prototype_patch as patcher
from pe_prototype import build, register
from pe_prototype_formats import COL_MEMBER, bounds, col3, dff, img, validate_buffers
from pe_prototype_site import stations
from pe_road_geometry import col_triangles


class PrototypeFormatTests(unittest.TestCase):
    def test_static_buffers_round_trip(self):
        vertices = [(0,0,0),(4,0,.1),(4,5,.1),(0,5,0)]
        faces = [(0,1,2),(0,2,3)]
        col_data = col3(vertices,faces,"testdeck",30998,0)
        mesh_entry = ("testdeck.dff",dff(vertices,faces,[(0,0),(1,0),(1,1),(0,1)],"road","testdeck"))
        payload = img([mesh_entry,(COL_MEMBER,col_data)])
        definition = {"name":"testdeck","id":30998,"texture":"road","surface":0,
                      "bounds":bounds(vertices),"faces":2,"upper_faces":2}
        stats = validate_buffers(payload,[definition])
        self.assertEqual(stats[0]["collision"],2)
        self.assertLess(stats[0]["max_contact_delta"],.004)
        self.assertEqual(col_triangles(col_data,0,"testdeck")[0][1][:2],(4.0,5.0))
        with self.assertRaises(ValueError):
            col_triangles(col_data[:-1],0,"testdeck")
        with self.assertRaisesRegex(ValueError,"unexpected data"):
            validate_buffers(img([mesh_entry,(COL_MEMBER,col_data+b"extra")]),[definition])
        with self.assertRaisesRegex(ValueError,"archive directory"):
            validate_buffers(img([mesh_entry]),[definition])

    def test_registration_is_additive_and_preserves_active_order(self):
        original = b"# test\r\nIMG DATA\\OLD.IMG\r\nIDE DATA\\OLD.IDE\r\nIPL DATA\\OLD.IPL\r\n"
        updated = register(original)
        self.assertEqual(b"".join(line for line in updated.splitlines(keepends=True)
                                  if b"pe_phase6" not in line),original)
        lines = updated.splitlines()
        types = [line.split()[0] for line in lines if b"pe_phase6" in line]
        self.assertEqual(types,[b"IMG",b"IDE",b"IPL"])

    def test_stations_keep_exact_ends_and_bound_distance(self):
        points = [(0,0,2),(3,0,8),(3,3,8)]
        expanded = stations(points,1.1)
        self.assertEqual((expanded[0],expanded[-1]),(points[0],points[-1]))
        self.assertEqual(len(expanded),7)

    def test_quantized_col_rejects_collinearity_but_keeps_vertical_faces(self):
        with self.assertRaisesRegex(ValueError,"thin quantized COL.*index 0"):
            col3(((0,0,0),(.02,.001,0),(.04,0,0)),((0,1,2),),"thin",1,0)
        points = ((0,0,0),(.02,0,0),(.04,0,.008))
        collision = col3(points,((0,1,2),),"vertical",1,0)
        self.assertEqual(len(col_triangles(collision,0,"vertical")),1)


class PrototypePatchTests(unittest.TestCase):
    def setUp(self):
        scratch = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (scratch/"analysis").mkdir()
        self.original = scratch/"game"
        self.target = scratch/"working"
        for root in (self.original,self.target):
            (root/"data").mkdir(parents=True)
            (root/"data/gta.dat").write_bytes(b"original format")
            (root/"fixture.txd").write_bytes(b"texture library")
        package = scratch/"analysis/package"
        package.mkdir()
        fields = []
        for name in sorted(patcher.FILES):
            data = f"new {name}".encode()
            relocated = package/"payload"/name
            relocated.parent.mkdir(parents=True,exist_ok=True)
            relocated.write_bytes(data)
            fields.append({"path":name,"bytes":len(data),"after":sha256(data).hexdigest(),
                           "before":patcher.digest(b"original format") if name=="data/gta.dat" else None})
        backup = package/"backup/data/gta.dat"
        backup.parent.mkdir(parents=True)
        backup.write_bytes(b"original format")
        evidence = json.dumps({"dependencies":[{"path":"game/fixture.txd",
            "source":["game/fixture.txd",None,None,"txd",None],
            "sha256":patcher.digest(b"texture library")}]}).encode()
        (package/"baseline.json").write_bytes(evidence)
        manifest = json.dumps({"schema":2,"files":fields,"evidence":{
            "baseline.json":patcher.digest(evidence)}}).encode()
        (package/"manifest.json").write_bytes(manifest)
        self.approval = patcher.digest(manifest)
        self.package = package

    def run_action(self,action,approved=True):
        return patcher.execute(self.package,self.target,self.original,action,
                               self.approval if approved else None,approved_target=self.target)

    def test_apply_reload_and_restore(self):
        first = self.run_action("dry-run")
        self.assertEqual(set(first["files"].values()),{"original"})
        with self.assertRaisesRegex(ValueError,"approved"):
            self.run_action("apply",False)
        with self.assertRaisesRegex(ValueError,"distinct"):
            patcher.execute(self.package,self.original,self.original,"apply",self.approval)
        self.assertEqual(set(self.run_action("apply")["files"].values()),{"prototype"})
        self.assertEqual(set(self.run_action("apply")["files"].values()),{"prototype"})
        self.assertEqual(set(self.run_action("rollback")["files"].values()),{"original"})
        self.assertEqual(set(self.run_action("rollback")["files"].values()),{"original"})
        self.assertEqual(sorted(p.relative_to(self.target).as_posix() for p in self.target.rglob("*")),
                         ["data","data/gta.dat","fixture.txd"])
        self.assertEqual((self.original/"data/gta.dat").read_bytes(),b"original format")

    def test_interruption_and_retry(self):
        writer = patcher.atomic_write
        def interrupted(path,data,new=False):
            if path.name=="gta.dat":
                raise OSError("simulated write interruption")
            writer(path,data,new)
        with patch.object(patcher,"atomic_write",interrupted):
            with self.assertRaisesRegex(OSError,"interruption"):
                self.run_action("apply")
        result = self.run_action("dry-run")["files"]
        self.assertEqual(result["data/gta.dat"],"original")
        self.assertEqual(result["data/pe_phase6/corridor.img"],"prototype")
        self.assertEqual(set(self.run_action("rollback")["files"].values()),{"original"})

    def test_dependency_and_dirty_payload_reject(self):
        texture = self.target/"fixture.txd"
        texture.write_bytes(b"foreign library")
        with self.assertRaisesRegex(ValueError,"dependency checksum"):
            self.run_action("apply")
        texture.write_bytes(b"texture library")
        self.run_action("apply")
        mod = self.target/"data/pe_phase6/corridor.img"
        mod.write_bytes(b"foreign mod")
        with self.assertRaisesRegex(ValueError,"both known states"):
            self.run_action("rollback")
        self.assertEqual(mod.read_bytes(),b"foreign mod")

    def test_transaction_uses_verified_payload_evidence_and_backup_bytes(self):
        relative = "data/pe_phase6/corridor.img"
        staged, evidence = self.package/"payload"/relative,self.package/"baseline.json"
        payload_bytes, evidence_bytes = staged.read_bytes(),evidence.read_bytes()
        validate = patcher.check_dependencies
        def mutate_stage(root,baseline,schema):
            staged.write_bytes(b"changed fixture payload")
            evidence.write_bytes(b'{"dependencies":[]}')
            self.assertEqual(baseline,evidence_bytes)
            validate(root,baseline,schema)
        with patch.object(patcher,"check_dependencies",mutate_stage):
            self.run_action("apply")
        self.assertEqual((self.target/relative).read_bytes(),payload_bytes)
        staged.write_bytes(payload_bytes)
        evidence.write_bytes(evidence_bytes)
        backup = self.package/"backup/data/gta.dat"
        lock = patcher.locked
        @contextmanager
        def mutate_backup(root,original):
            with lock(root,original):
                backup.write_bytes(b"changed fixture backup")
                yield
        with patch.object(patcher,"locked",mutate_backup):
            self.run_action("rollback")
        self.assertEqual((self.target/"data/gta.dat").read_bytes(),b"original format")

    def test_approval_for_one_copy_cannot_publish_to_another(self):
        other = self.target.parent/"other"
        (other/"data").mkdir(parents=True)
        (other/"data/gta.dat").write_bytes(b"original format")
        with self.assertRaisesRegex(ValueError,"approved target copy"):
            patcher.execute(self.package,other,self.original,"apply",self.approval,
                            approved_target=self.target)
        self.assertFalse((other/".pe_phase6_journal.json").exists())

    def test_registration_stays_inactive_when_target_resource_changes(self):
        writer = patcher.atomic_write
        def change_target(path,data,new=False):
            writer(path,data,new)
            if path.name=="corridor.img":
                path.write_bytes(b"other writer")
        with patch.object(patcher,"atomic_write",change_target):
            with self.assertRaisesRegex(ValueError,"known states"):
                self.run_action("apply")
        self.assertEqual((self.target/"data/gta.dat").read_bytes(),b"original format")


class InstalledPrototypeTests(unittest.TestCase):
    def test_regeneration_and_seams(self):
        index = WORKSPACE/"analysis/project_eagle_world.sqlite"
        if not index.exists() or not (WORKSPACE/"analysis/world_builder.sqlite").exists():
            self.skipTest("local game and planning snapshots required")
        report,manifest,buffers = build(WORKSPACE,index)
        result = report["validation"]
        self.assertEqual(result["road_samples"],66)
        self.assertEqual(len(manifest["files"]),4)
        self.assertLess(result["profile_grade"],.08)
        self.assertTrue(all(i["max_xy"]<=.15 and i["max_z"]<=.025 for i in result["seams"]))
        self.assertTrue(all(i["max_contact_delta"]<=.025 for i in result["round_trip"]))
        _,_,again = build(WORKSPACE,index)
        self.assertEqual(buffers,again)


if __name__=="__main__":
    unittest.main()
