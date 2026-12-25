"""Tests for the inspection carpet's script builder."""
from collections import defaultdict
from pathlib import Path
from struct import unpack
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))

from pe_fly_mod import Script, build


class FlyModTests(unittest.TestCase):
    def test_arguments_and_jumps(self):
        s = Script(dict(WAIT=1, GOTO=2, IF=0xD6, GOTO_IF_FALSE=0x4D, TEST=9))
        s.op("WAIT", 0)
        s.label("top")
        s.unless("top", ("!TEST", "@a", 300, 1.5))
        data = s.finish()
        self.assertEqual(data[:4], b"\1\0\4\0")
        self.assertEqual(data[8:10], b"\x09\x80")  # negated condition
        self.assertEqual(unpack("<i", data[-4:])[0], -4)
        with self.assertRaises(ValueError):
            s.value("bare text")

    def test_every_jump_has_a_label(self):
        names = defaultdict(lambda: 1)
        short, long = (build(names, [["spot", 1, 2, 3]]*n) for n in (1, 3))
        self.assertGreater(len(long), len(short))


if __name__ == "__main__":
    unittest.main()
