# -*- coding: utf-8 -*-
"""Per-column Mania flip overrides and official help coverage."""
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from render.mania_skin_preview import _column_flip, _choice
from data.param_help import help_for
import skin_customizer as sc


class ManiaColumnOverrides(unittest.TestCase):
    def test_column_flip_overrides_global_and_requires_upside_down(self):
        vals = {"UpsideDown": "1", "NoteFlipWhenUpsideDown": "0", "NoteFlipWhenUpsideDown1": "1",
                "NoteFlipWhenUpsideDown1H": "0", "NoteFlipWhenUpsideDown1L": ""}
        self.assertFalse(_column_flip(vals, True, "NoteFlipWhenUpsideDown", 0))
        self.assertTrue(_column_flip(vals, True, "NoteFlipWhenUpsideDown", 1))
        self.assertFalse(_column_flip(vals, True, "NoteFlipWhenUpsideDown", 1, "H"))
        self.assertFalse(_column_flip(vals, True, "NoteFlipWhenUpsideDown", 1, "L"))  # empty -> global default
        self.assertFalse(_column_flip(vals, False, "NoteFlipWhenUpsideDown", 1))
        self.assertTrue(_column_flip({}, True, "KeyFlipWhenUpsideDown", 0))  # absent = enabled

    def test_per_column_hold_body_style_falls_back_to_global(self):
        vals = {"NoteBodyStyle": "1", "NoteBodyStyle0": "0", "NoteBodyStyle2": "2", "NoteBodyStyle3": ""}
        style = int(_choice(vals.get("NoteBodyStyle"), 1))
        self.assertEqual(int(_choice(vals.get("NoteBodyStyle0"), style)), 0)
        self.assertEqual(int(_choice(vals.get("NoteBodyStyle1"), style)), 1)
        self.assertEqual(int(_choice(vals.get("NoteBodyStyle2"), style)), 2)
        self.assertEqual(int(_choice(vals.get("NoteBodyStyle3"), style)), 1)

    def test_combo_default_is_25_percent_and_hit_defaults_to_75_percent(self):
        self.assertEqual(sc.TweaksTab._default_combo_params()["alpha"], 0.25)
        self.assertEqual(sc.TweaksTab._default_hit_params()["alpha"], 0.75)
        self.assertTrue(sc.TweaksTab._is_default_combo({"color": "#ffffff", "alpha": 0.25, "scale": 100.0}))
        self.assertFalse(sc.TweaksTab._is_default_combo({"color": "#ffffff", "alpha": 1.0, "scale": 100.0}))
        self.assertTrue(sc.TweaksTab._is_default_hit({"color": "#ffffff", "alpha": 0.75, "scale": 100.0}))
        self.assertFalse(sc.TweaksTab._is_default_hit({"color": "#ffffff", "alpha": 1.0, "scale": 100.0}))

    def test_every_listed_parameter_has_chinese_and_english_help(self):
        for _group, fields in sc.SkinEditorTab.PARAM_GROUPS:
            for key in fields:
                self.assertIsNotNone(help_for(key, "zh"), key)
                self.assertIsNotNone(help_for(key, "en"), key)
        for key in ("KeyFlipWhenUpsideDown7", "NoteFlipWhenUpsideDown7H", "NoteFlipWhenUpsideDown7L",
                    "NoteFlipWhenUpsideDown7T", "NoteBodyStyle7", "ColourLight7", "ColourHold"):
            self.assertIsNotNone(help_for(key, "zh"), key)
            self.assertIsNotNone(help_for(key, "en"), key)


if __name__ == "__main__":
    unittest.main()
