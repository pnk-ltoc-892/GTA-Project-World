from pathlib import Path
import sys
import tempfile
import unittest

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(WORKSPACE/"tools"))

from pe_anne_argal_trial import build, merge_placements
from pe_prototype_patch import FILES, INTEGRATED_FILES, INTEGRATED_ROOT, digest, execute
from pe_terrain import encoded, register_variant


def rows(*models):
    return ("inst\r\n"+"\r\n".join(f"{ident}, {name}, 0, 100, 200, 20, 0, 0, 0, 1, -1"
                                  for ident,name in models)+"\r\nend\r\n").encode()


class CombinedAnneArgalTests(unittest.TestCase):
    def test_merge_keeps_the_lamp_and_replaces_exactly_the_road_and_fill(self):
        r,f,l = (30998,"pe6argalroad"),(30999,"pe6argalfill"),(1294,"mlamppost")
        a,b,d = (30996,"pe7argalwest"),(30997,"pe7argaleast"),(30995,"pe8argalroad")
        combined,models = merge_placements(rows(r,f,l),rows(r,a,b,l),rows(d,f,l))
        self.assertEqual(combined,rows(d,a,b,l))
        self.assertEqual([p.model for p in models],[30995,30996,30997,1294])
        with self.assertRaisesRegex(ValueError,"replace only"):
            merge_placements(rows(r,f,l),rows(r,a,b,l),rows(d,f,(1294,"otherlamp")))

    def test_combined_transaction_restores_phase6_registration(self):
        with tempfile.TemporaryDirectory() as scratch:
            w = Path(scratch)
            stage = w/"analysis/stage"
            target,original = w/"copy",w/"game"
            (target/"data/pe_phase6").mkdir(parents=True)
            original.mkdir()
            (stage/"backup/data").mkdir(parents=True)
            prior = (b"IMG data\\pe_phase6\\corridor.img\r\nIDE data\\pe_phase6\\corridor.ide\r\n"
                     b"IPL data\\pe_phase6\\corridor.ipl\r\n")
            (target/"data/gta.dat").write_bytes(prior)
            (stage/"backup/data/gta.dat").write_bytes(prior)
            old = {p:p.encode() for p in FILES if p!="data/gta.dat"}
            for p,data in old.items():
                (target/p).write_bytes(data)
            after = register_variant(prior,INTEGRATED_ROOT,"corridor",resources=("terrain","road"))
            self.assertIn(b"terrain.img\r\n",after)
            self.assertIn(b"road.img\r\n",after)
            self.assertEqual(after.count(b"IPL "),1)
            out = []
            for p in sorted(INTEGRATED_FILES):
                path = stage/"payload"/p
                path.parent.mkdir(parents=True,exist_ok=True)
                data = after if p=="data/gta.dat" else p.encode()
                path.write_bytes(data)
                out.append({"path":p,"bytes":len(data),"before":digest(prior) if p=="data/gta.dat" else None,
                            "after":digest(data)})
            evidence = encoded({"dependencies":[],"checksums":{p:digest(data) for p,data in old.items()}})
            (stage/"baseline.json").write_bytes(evidence)
            manifest = encoded({"schema":6,"files":out,"evidence":{"baseline.json":digest(evidence)}})
            (stage/"manifest.json").write_bytes(manifest)
            opts = {"integrated":True,"approved_target":target}
            execute(stage,target,original,"apply",digest(manifest),**opts)
            self.assertEqual((target/"data/gta.dat").read_bytes(),after)
            execute(stage,target,original,"rollback",digest(manifest),**opts)
            self.assertEqual((target/"data/gta.dat").read_bytes(),prior)
            self.assertFalse((target/INTEGRATED_ROOT).exists())
            self.assertTrue(all((target/p).read_bytes()==data for p,data in old.items()))

    @unittest.skipUnless(all((WORKSPACE/"analysis"/p).is_file() for p in
                         ("phase6_runtime_receipt.json","phase7_stage_summary.json","phase8_stage_summary.json",
                          "project_eagle_world.sqlite")),"requires local private stage sources")
    def test_installed_inputs_rebuild_combined_stage(self):
        args = WORKSPACE,WORKSPACE/"analysis/project_eagle_world.sqlite"
        report,bundle = build(*args)
        self.assertEqual(report["serialized_shared_rail_checks"],134)
        self.assertEqual(report["placements"],[30995,30996,30997,1294])
        self.assertEqual(bundle,build(*args)[1])
