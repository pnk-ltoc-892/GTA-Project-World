"""A step is remembered by its name: two with one name would let a failed one count as done."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import build_region


class Steps(unittest.TestCase):
    def test_every_step_of_a_stage_has_its_own_name(self):
        for stage, rows in build_region.steps("10a-redland-south").items():
            titles = [r[0] for r in rows]
            self.assertEqual(sorted(set(titles)), sorted(titles), stage)


if __name__ == "__main__":
    unittest.main()
