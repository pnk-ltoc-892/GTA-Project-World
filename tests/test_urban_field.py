from pathlib import Path
import sys
import tempfile
import unittest

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(WORKSPACE/"tools"))

from pe_prototype_patch import FILES, INTEGRATED_FILES, URBAN_FILES, digest, execute
from pe_terrain import encoded
from pe_urban_field import append_ipl, build, walk_report


class UrbanFieldTests(unittest.TestCase):
    def test_access_measures_hidden_horizontal_and_vertical_discontinuities(self):
        def strip(x,u,z):
            a,b,c,d = (x,0,z),(u,0,z),(u,1,z),(x,1,z)
            return [(a,b,c),(a,c,d)]
        full = strip(0,2,0)
        self.assertEqual(walk_report((0,.5),(2,.5),[full,full],max_gap=.04,max_curb=.18)["gap"],0)
        for broken in (strip(0,.9,0)+strip(1.1,2,0),strip(0,1,0)+strip(1,2,.25)):
            with self.assertRaisesRegex(ValueError,"access trace failed"):
                walk_report((0,.5),(2,.5),[full,broken],max_gap=.04,max_curb=.18)

    def test_field_transaction_preserves_combined_installation(self):
        with tempfile.TemporaryDirectory() as scratch:
            w = Path(scratch)
            stage,target,original = w/"analysis/stage",w/"copy",w/"game"
            (stage/"backup/data").mkdir(parents=True)
            original.mkdir()
            prior = b"IPL data\\pe_anne_argal_trial\\corridor.ipl\r\n"
            (stage/"backup/data/gta.dat").write_bytes(prior)
            (target/"data").mkdir(parents=True)
            (target/"data/gta.dat").write_bytes(prior)
            required = {p:p.encode() for p in (FILES|INTEGRATED_FILES)-{"data/gta.dat"}}
            for p,data in required.items():
                f = target/p
                f.parent.mkdir(parents=True,exist_ok=True)
                f.write_bytes(data)
            after = append_ipl(prior)
            self.assertTrue(after.startswith(prior))
            with self.assertRaisesRegex(ValueError,"unused urban paths"):
                append_ipl(after)
            paths = []
            for p in sorted(URBAN_FILES):
                path = stage/"payload"/p
                path.parent.mkdir(parents=True,exist_ok=True)
                content = after if p=="data/gta.dat" else b"stock IPL"
                path.write_bytes(content)
                paths.append({"path":p,"before":digest(prior) if p=="data/gta.dat" else None,
                              "after":digest(content),"bytes":len(content)})
            baseline = encoded({"dependencies":[],"checksums":{p:digest(d) for p,d in required.items()}})
            (stage/"baseline.json").write_bytes(baseline)
            manifest = encoded({"schema":7,"files":paths,"evidence":{"baseline.json":digest(baseline)}})
            (stage/"manifest.json").write_bytes(manifest)
            opts = {"urban":True,"approved_target":target}
            self.assertEqual(set(execute(stage,target,original,**opts)["files"].values()),{"original"})
            dependency = "data/pe_anne_argal_trial/road.img"
            (target/dependency).write_bytes(b"unexpected content")
            with self.assertRaisesRegex(ValueError,"prerequisite files"):
                execute(stage,target,original,"apply",digest(manifest),**opts)
            (target/dependency).write_bytes(required[dependency])
            execute(stage,target,original,"apply",digest(manifest),**opts)
            self.assertEqual((target/"data/gta.dat").read_bytes(),after)
            execute(stage,target,original,"rollback",digest(manifest),**opts)
            self.assertEqual((target/"data/gta.dat").read_bytes(),prior)
            self.assertTrue(all((target/p).read_bytes()==d for p,d in required.items()))

    @unittest.skipUnless(
        all((WORKSPACE/"analysis"/p).is_file() for p in
            ("anne_argal_integrated_summary.json","project_eagle_world.sqlite","asset_registry.sqlite")),
        "requires private staged and indexed assets",
    )
    def test_surveyed_cm03_building_and_access_round_trip(self):
        args = WORKSPACE,WORKSPACE/"analysis/project_eagle_world.sqlite"
        result,bundle = build(*args)
        self.assertEqual(result["placements"],1)
        self.assertEqual(result["placement"]["model"],111261)
        self.assertEqual(len(result["survey"]["traces"]),5)
        self.assertTrue(all(t["gap"]<=.04 for t in result["survey"]["traces"]))
        self.assertEqual(bundle,build(*args)[1])
