"""People and cars of the new towns: pe_zones.py."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"tools")]
import pe_zones as Z  # noqa: E402


class Kinds(unittest.TestCase):
    def test_a_zone_gets_the_kind_of_most_of_its_land(self):
        rows = [("A", 100, 0, None), ("A", 300, 5, 1), ("B", 50, 9, None), (None, 900, 3, None)]
        self.assertEqual({"A": (5, 1), "B": (9, None)}, Z.chosen(rows))

    def test_kinds_of_the_main_script_stay(self):
        self.assertEqual({}, Z.chosen([("A", 100, 0, None)], {"A"}))

    def test_the_script_is_written_as_the_main_script_writes_it(self):
        self.assertEqual(b"\x01\x00\x04\x00"b"\x67\x07\x09PCTZ01\0\0\x04\x09"b"\x74\x08\x09PCTZ01\0\0\x04\x02"b"\x93\x0a", Z.script({"PCTZ01": (9, 2)}))

    def test_a_long_name_is_refused(self):
        with self.assertRaises(ValueError):
            Z.script({"TOOLONG8": (1, None)})


if __name__ == "__main__":
    unittest.main()
