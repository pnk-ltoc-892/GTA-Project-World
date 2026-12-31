from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_original as original  # noqa: E402
from pe_where import game, recorded, same_game  # noqa: E402


class OriginalTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.files = {"data/gta.dat": b"old list", "gta_sa.exe": b"program", "models/a.img": b"models"}
        (self.root/"config").mkdir()
        (self.root/original.LIST).write_text(json.dumps({n: [len(b), sha256(b).hexdigest()] for n, b in self.files.items()}))
        for name, raw in {**self.files, "data/gta.dat": b"our list", "pe_originals/data/gta.dat": b"old list", "data/pew_x/new.img": b"ours"}.items():
            path = self.root/"root"/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)

    def held(self):
        target = self.root/"game"
        return {p.relative_to(target).as_posix(): p.read_bytes() for p in target.rglob("*") if p.is_file()}

    def test_a_single_original_file_is_found_wherever_it_lies(self):
        self.assertEqual(b"old list", original.original_file(self.root, "data/gta.dat").read_bytes())
        self.assertEqual(b"program", original.original_file(self.root, "gta_sa.exe").read_bytes())
        (self.root/"root/pe_originals/data/gta.dat").unlink()
        with self.assertRaises(ValueError):
            original.original_file(self.root, "data/gta.dat")

    def test_a_tool_that_needs_the_whole_original_stops_without_it(self):
        with self.assertRaises(SystemExit):
            original.whole(self.root)
        original.fill(self.root)
        original.whole(self.root)

    def test_the_original_is_made_from_our_game_and_removed_again(self):
        self.assertEqual(original.fill(self.root), 3)
        self.assertEqual(self.held(), self.files)
        self.assertEqual(original.fill(self.root), 0)
        (self.root/"game/mods").mkdir()
        (self.root/"game/mods/car.dff").write_bytes(b"car")
        self.assertEqual(original.empty(self.root), (3, ["mods/car.dff"]))
        self.assertEqual(self.held(), {"mods/car.dff": b"car"})

    def test_the_last_original_is_never_removed(self):
        original.fill(self.root)
        (self.root/"root/gta_sa.exe").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            original.empty(self.root)
        self.assertEqual(self.held(), self.files)
        with self.assertRaises(ValueError):
            original.keep(self.root, "gta_sa.exe")

    def test_a_file_is_saved_before_its_first_change(self):
        self.assertTrue(original.keep(self.root, "gta_sa.exe"))
        (self.root/"root/gta_sa.exe").write_bytes(b"changed")
        self.assertEqual(original.fill(self.root), 3)
        self.assertEqual(self.held(), self.files)

    def test_receipts_name_the_game_from_the_project_folder(self):
        self.assertEqual(game(self.root), self.root/"root")
        self.assertEqual(recorded(self.root, self.root/"root"), "root")
        self.assertTrue(same_game(self.root, "root"))
        self.assertFalse(same_game(self.root, "game"))
        (self.root/"config/game.json").write_text(json.dumps({"game": (self.root/"elsewhere").as_posix()}))
        self.assertEqual(game(self.root), self.root/"elsewhere")
        self.assertEqual("root", recorded(self.root, self.root/"elsewhere"))
        self.assertTrue(same_game(self.root, "root"))

    def test_the_environment_moves_the_game_of_this_project_only(self):
        before = os.environ.get("PE_GAME")
        os.environ["PE_GAME"] = "C:/elsewhere"
        try:
            self.assertEqual(game(self.root), self.root/"root")
            self.assertEqual(game(Path(__file__).resolve().parents[1]), Path("C:/elsewhere"))
        finally:
            del os.environ["PE_GAME"]
            if before is not None:
                os.environ["PE_GAME"] = before


if __name__ == "__main__":
    unittest.main()
