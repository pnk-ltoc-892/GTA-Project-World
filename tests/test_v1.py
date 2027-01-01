from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_original as original  # noqa: E402
import pe_setup as setup  # noqa: E402
import pe_v1 as v1  # noqa: E402


class VersionTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.root = self.base/"project"
        (self.root/"config").mkdir(parents=True)
        stock = {"gta_sa.exe": b"program", "data/gta.dat": b"old list", "CLEO/off.cs": b"script"}
        (self.root/original.LIST).write_text(json.dumps({n: [len(b), sha256(b).hexdigest()] for n, b in stock.items()}))
        self.put("root/gta_sa.exe", b"program")
        self.put("root/data/gta.dat", b"our list")
        self.put("root/data/pew_x/new.img", b"ours")
        self.put("root/secrets.local.json", b"private")
        self.put("root/PECore.log", b"noise")
        self.put("root/README.md", b"what goes here")
        v1.record(self.root)

    def put(self, name, raw):
        path = self.root/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def test_only_our_changes_are_recorded(self):
        ours = json.loads((self.root/v1.OURS).read_text())
        self.assertEqual({"data/gta.dat", "data/pew_x/new.img", "CLEO/off.cs"}, set(ours))
        self.assertIsNone(ours["CLEO/off.cs"])

    def test_check_names_changed_missing_and_added_files(self):
        self.assertEqual(([], [], []), v1.check(self.root))
        self.put("root/data/gta.dat", b"bad list")
        self.put("root/data/pew_y/later.img", b"later")
        (self.root/"root/gta_sa.exe").unlink()
        self.assertEqual((["data/gta.dat"], ["gta_sa.exe"], ["data/pew_y/later.img"]), v1.check(self.root))

    def test_the_packs_hold_no_private_files_and_unpack_without_overwriting(self):
        self.put("analysis/plan.json", b"plan")
        self.put("analysis/regions/a/trial_packages/x/big.img", b"stored elsewhere")
        self.put("data/lines.csv", b"lines")
        v1.packs(self.root, self.base/"out")
        with ZipFile(self.base/"out/project-eagle-v1.zip") as z:
            self.assertEqual(["data/gta.dat", "data/pew_x/new.img", "gta_sa.exe"], sorted(z.namelist()))
        work = self.base/"out/project-eagle-work-pack.zip"
        clone = self.base/"clone"
        (clone/"data").mkdir(parents=True)
        (clone/"data/lines.csv").write_bytes(b"newer")
        self.assertEqual((1, 1), setup.unpack(work, clone))
        self.assertEqual((b"plan", b"newer"), ((clone/"analysis/plan.json").read_bytes(), (clone/"data/lines.csv").read_bytes()))

    def test_a_changed_game_or_a_folder_inside_the_project_is_not_packed(self):
        with self.assertRaises(SystemExit):
            v1.packs(self.root, self.root/"out")
        self.put("root/data/gta.dat", b"bad list")
        with self.assertRaises(SystemExit):
            v1.packs(self.root, self.base/"out")

    def test_packs_go_into_a_new_folder_under_archive_and_never_over_older_ones(self):
        self.put("analysis/plan.json", b"plan")
        v1.packs(self.root, self.root/"archive/v1.1")
        before = (self.root/"archive/v1.1/project-eagle-v1.zip").read_bytes()
        for folder in ("archive/v1.1", "archive", "archive/../data"):
            with self.assertRaises(SystemExit):
                v1.packs(self.root, self.root/folder)
        self.assertEqual(before, (self.root/"archive/v1.1/project-eagle-v1.zip").read_bytes())

    def test_a_pack_that_leads_elsewhere_is_refused(self):
        for name in ("root/gta_sa.exe", "../outside.txt"):
            with ZipFile(self.base/"bad.zip", "w") as z:
                z.writestr(name, "x")
            with self.assertRaises(ValueError):
                setup.unpack(self.base/"bad.zip", self.root)


if __name__ == "__main__":
    unittest.main()
