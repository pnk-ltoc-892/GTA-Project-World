"""Tests for working-copy SHA-256 baseline verification and updates."""
from pathlib import Path
import sys
import tempfile
import unittest

WORKSPACE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSPACE / "tools"))

from pe_baseline_verify import (
    file_sha256,
    update_working_copy_baseline,
    verify_working_copy_baseline,
)


class BaselineVerifyTests(unittest.TestCase):
    def test_verify_and_update_baseline_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "working"
            (target / "data").mkdir(parents=True)
            gta = target / "data" / "gta.dat"
            gta.write_bytes(b"IMG data\\gta3.img\n")
            bp = root / "baseline.json"
            res = update_working_copy_baseline(root, target, "a" * 64, ["data/gta.dat"], bp)
            self.assertEqual(res["hashed_files"], 1)
            checked = verify_working_copy_baseline(root, target, bp)
            self.assertEqual(checked["verified"], 1)

            # Mutating the file must fail verification
            gta.write_bytes(b"MODIFIED")
            with self.assertRaises(ValueError):
                verify_working_copy_baseline(root, target, bp)

    def test_rejects_prototype_sentinel_in_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "working"
            (target / "data").mkdir(parents=True)
            (target / "data" / "gta.dat").write_bytes(b"ok")
            bp = root / "baseline.json"
            bp.write_text(
                '{"files":[{"rel_path":"data/gta.dat","sha256":"prototype"}]}',
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                verify_working_copy_baseline(root, target, bp)

    def test_file_sha256_matches_known_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "sample.bin"
            f.write_bytes(b"abc")
            size, digest = file_sha256(f)
            self.assertEqual(size, 3)
            self.assertEqual(
                digest,
                "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            )
