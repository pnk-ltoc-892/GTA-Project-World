from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from pe_engine_limits import limit, placed, raised


class EngineLimits(unittest.TestCase):
    TEXT = "[IPL]\r\n; IPL : inst section, buildings (13000)\r\nBuildings = 100000\r\n\r\nDummies = 50000\r\n"

    def test_only_the_limit_changes(self):
        text = raised(self.TEXT, {"Buildings": 300000})
        self.assertEqual(300000, limit(text))
        self.assertEqual(self.TEXT, text.replace("300000", "100000"))

    def test_a_missing_limit_is_refused(self):
        self.assertRaises(ValueError, raised, "[IPL]\nDummies = 50000\n", {"Buildings": 300000})

    def test_only_objects_are_counted(self):
        self.assertEqual(2, placed(["# made by us", "inst", "1, a, 0, 1, 2, 3, 0, 0, 0, 1, -1", "", "# note", "2, b, 0, 1, 2, 3, 0, 0, 0, 1, -1", "end", "cull", "1, 2, 3", "end"]))


if __name__ == "__main__":
    unittest.main()
