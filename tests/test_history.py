from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from pe_history import Store, need, package  # noqa: E402
from pe_prototype_formats import img  # noqa: E402


class HistoryTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.base = "analysis/regions/x/release/abc/cumulative/trial_packages/"
        self.files = {}
        for name, rows in (("one", [("a.dff", b"A"*3000), ("b.dff", b"B"*5000)]), ("two", [("a.dff", b"A"*3000), ("c.dff", b"C"*100)])):
            for path, raw in (("manifest.json", name.encode()), ("payload/batch.img", img(rows)), ("payload/empty.ipl", b"")):
                target = self.root/self.base/name/path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
                self.files[target] = raw
        Store(self.root).add(list(self.files))

    def test_a_release_comes_back_as_it_was(self):
        self.assertEqual(Store(self.root).check(), len(set(self.files.values())))
        for path in self.files:
            path.unlink()
        for name in ("one", "two"):
            for path in sorted((self.root/self.base/name).rglob("*"), reverse=True):
                path.rmdir()
            (self.root/self.base/name).rmdir()
        found = package("two", self.root)
        self.assertEqual({p: p.read_bytes() for p in found.rglob("*") if p.is_file()}, {p: b for p, b in self.files.items() if "two" in p.parts})
        self.assertFalse((self.root/self.base/"one").exists())
        need(self.root/self.base/"one", self.root)
        self.assertTrue(all(p.read_bytes() == b for p, b in self.files.items()))
        self.assertEqual(Store(self.root).tidy(), len(self.files))
        self.assertFalse((self.root/self.base).exists())

    def test_later_files_are_added_and_changed_ones_are_not_overwritten(self):
        more = self.root/self.base/"three/manifest.json"
        more.parent.mkdir()
        more.write_bytes(b"three")
        Store(self.root).add([more])
        store = Store(self.root)
        self.assertEqual(store.check(), len(set(self.files.values()))+1)
        more.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            store.restore(self.base+"three")


if __name__ == "__main__":
    unittest.main()
