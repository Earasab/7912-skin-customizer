# -*- coding: utf-8 -*-
"""ColourLight alpha is a placeholder in skin files; opacity belongs to StageLight."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data import stage_light as sl


class ColourLightNormalization(unittest.TestCase):
    def test_only_mania_colour_light_gets_opaque_placeholder(self):
        source = ("\ufeff[General]\r\nColourLight1: 1,2,3,128\r\n"
                  "[Mania]\r\nKeys: 2\r\n  ColourLight1: 10,20,30,128 // keep\r\n"
                  "  ColourLight2: 40, 50, 60\r\n  Colour1: 0,0,0,204\r\n"
                  "[Colours]\r\nColourLight1: 7,8,9,128\r\n")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "skin.ini"
            path.write_bytes(source.encode("utf-8"))
            before = path.read_bytes()
            self.assertEqual(sl.normalize_colour_light_alpha(d, dry_run=True)["changed"], 2)
            self.assertEqual(path.read_bytes(), before)
            result = sl.normalize_colour_light_alpha(d)
            self.assertEqual(result["changed"], 2)
            expected = source.replace("10,20,30,128 // keep", "10,20,30,255 // keep").replace(
                "40, 50, 60\r\n", "40, 50, 60,255\r\n")
            self.assertEqual(path.read_bytes(), expected.encode("utf-8"))
            self.assertEqual(sl.normalize_colour_light_alpha(d, dry_run=True)["changed"], 0)

    def test_colour_light_help_explains_255_and_where_to_adjust_opacity(self):
        from data.param_help import help_for
        for lang in ("zh", "en"):
            summary, detail = help_for("ColourLight3", lang)
            self.assertIn("255", summary + detail)
            self.assertIn("stable", detail.lower())
            self.assertIn("lazer", detail.lower())
            self.assertIn("StageLight", detail)
        self.assertIn("贴图调整 → 舞台灯光", help_for("ColourLight1", "zh")[1])
        self.assertIn("Tweaks → Stage light", help_for("ColourLight1", "en")[1])

    def test_position_sync_rules_are_builtin_help_not_ini_comments(self):
        from data.param_help import help_for
        import skin_customizer as sc
        self.assertIn("同步", help_for("HitPosition", "zh")[1])
        self.assertIn("不会改变 HitPosition", help_for("LightPosition", "zh")[1])
        self.assertIn("also updates LightPosition", help_for("HitPosition", "en")[1])
        self.assertIn("leaves HitPosition unchanged", help_for("LightPosition", "en")[1])
        self.assertFalse(hasattr(sc.SkinEditorTab, "_seed_rule_remarks"))


if __name__ == "__main__":
    unittest.main()
