from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import pe_hud as hud  # noqa: E402

CORE = "[GPS]\r\nRadarClipX = 40.0\r\nRadarClipBottom = 28.0\r\nRadarClipSize = 85.0\r\nRadarClipExpand = 3.0\r\nOther = false\r\n"


class Display(unittest.TestCase):
    def test_a_function_ends_with_its_own_line(self):
        text = "a = 1\nHud.X = function(b)\n\tif b then\n\t\tc()\n\tend\nend\nHud.Y = 2\n"
        a, b = hud.function(text, "Hud.X")
        self.assertEqual(text[b:], "Hud.Y = 2\n")
        self.assertEqual(text[:a], "a = 1\n")
        with self.assertRaises(ValueError):
            hud.function(text, "Hud.Z")

    def test_only_the_frame_changes_in_the_core_settings_and_comes_back(self):
        ours = hud.framed(CORE)
        self.assertIn("RadarClipSize = 135.0\r\n", ours)
        self.assertIn("Other = false", ours)
        self.assertEqual(hud.original(ours, CORE), CORE)

    def test_every_new_function_is_closed(self):
        import re
        for name, text in hud.WHOLE.items():
            code = re.sub(r'"[^"]*"|--[^\n]*', "", text)
            opened = len(re.findall(r"\b(?:function|if|for|do)\b", code))-len(re.findall(r"\bfor\b", code))
            self.assertEqual(opened, len(re.findall(r"\bend\b", code)), name)

    @unittest.skipUnless((hud.COPY/hud.SCRIPT).exists(), "needs the game's files")
    def test_the_original_script_takes_every_change(self):
        original = hud.original_file(hud.ROOT, hud.SCRIPT).read_bytes().decode("latin-1")
        for full in (False, True):
            text = hud.changed(original, full)
            self.assertEqual(text.count("\n"), text.count("\r\n"))
            self.assertEqual(text.count("radarFree = false"), 2)
            self.assertEqual("DrawFlatBar" in text, full)

    @unittest.skipUnless((hud.COPY/hud.SCRIPT).exists(), "needs the game's files")
    def test_the_map_alone_leaves_the_rest_of_the_display(self):
        original = hud.original_file(hud.ROOT, hud.SCRIPT).read_bytes().decode("latin-1").replace("\r\n", "\n")
        ours = hud.changed(hud.original_file(hud.ROOT, hud.SCRIPT).read_bytes().decode("latin-1")).replace("\r\n", "\n")
        for head in hud.WHOLE:
            if head not in hud.MAP:
                (a, b), (c, d) = hud.function(original, head), hud.function(ours, head)
                self.assertEqual(original[a:b], ours[c:d], head)


if __name__ == "__main__":
    unittest.main()
