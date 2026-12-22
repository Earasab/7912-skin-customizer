# -*- coding: utf-8 -*-
"""INI parameter search matches original English names; curated catalogue covers Mania commands."""
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import skin_customizer as sc


class IniParamCatalog(unittest.TestCase):
    def test_search_normalises_case_spacing_and_colour_spelling(self):
        norm = sc.SkinEditorTab._param_name
        self.assertEqual(norm("color hold"), norm("ColourHold"))
        self.assertEqual(norm("COLOUR-HOLD"), norm("ColourHold"))
        self.assertEqual(norm("light frame per second"), norm("LightFramePerSecond"))
        self.assertIn(norm("colourh"), norm("ColourHold"))
        self.assertNotIn("zzzz", norm("ColourHold"))

    def test_previous_missing_mania_commands_are_listed(self):
        names = {key for _group, fields in sc.SkinEditorTab.PARAM_GROUPS for key in fields}
        for key in ("ColourHold", "ColourColumnLine", "ColourKeyWarning", "ColourBreak", "ColumnRight",
                    "SeparateScore", "LightFramePerSecond", "KeyFlipWhenUpsideDown", "NoteFlipWhenUpsideDown",
                    "StageLeft", "StageRight", "StageBottom", "WarningArrow",
                    "Hit0", "Hit50", "Hit100", "Hit200", "Hit300", "Hit300g"):
            self.assertIn(key, names)
        flat = [key for _group, fields in sc.SkinEditorTab.PARAM_GROUPS for key in fields]
        self.assertEqual(len(flat), len(set(flat)), "parameter must belong to one group only")


if __name__ == "__main__":
    unittest.main()
