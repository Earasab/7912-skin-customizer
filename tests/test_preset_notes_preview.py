# -*- coding: utf-8 -*-
"""Old preset Notes records map explicitly to current Note Studio recipes."""
import unittest
from data import note_studio as ns
from data import preset_notes as pn


class PresetNotesMapping(unittest.TestCase):
    def setUp(self):
        self.state = ns._empty_state()

    def test_all_mappable_legacy_notes_use_current_palette_and_shapes(self):
        cases = [
            ("For NEW players", "Pastel Palette", "Tap- bold", "LN- square", "pastel", "Tap- bold", "LN- square"),
            ("Default - Bar", "Pastel Palette", "Tap- bold", "LN- nail", "pastel", "Tap- bold", "LN- nail"),
            ("For Percy Players", "Pastel Palette", "Tap- bold", "LN- percy", "pastel", "Tap- bold", "LN- percy"),
            ("For Mapper", "Monochrome Palette", "Tap- light", "LN- classic", "monochrome", "Tap- light", "LN- classic"),
            ("LN WALL Bar", "Monochrome Palette", "Tap- bold", "LN- line", "monochrome", "Tap- bold", "LN- line"),
            ("LN WALL Circle", "Pastel Palette", "LN&Tap- circle", "LN- dash", "pastel", "Tap- circle", "LN- dash"),
            ("Default - Circle", "Pastel Palette", None, "LN&Tap- circle", "pastel", "Tap- circle", "LN- circle"),
        ]
        for name, old_pal, old_tap, old_ln, wid, ws, wln in cases:
            notes = {"palette": old_pal, "tap": old_tap, "ln": old_ln}
            draft = pn.legacy_studio_draft(notes)
            self.assertEqual((draft["palette"], draft["tap_shape"], draft["ln_shape"]), (wid, ws, wln), name)
            cand = pn.resolve_preview(self.state, notes)
            self.assertEqual(cand["palette"]["id"], wid, name)
            self.assertEqual(cand["tap"]["shape"]["name"], ws, name)
            self.assertEqual(cand["ln"]["shape"]["name"], wln, name)
            self.assertTrue(cand["tap"]["shape"]["builtin"] and cand["ln"]["shape"]["builtin"])
            self.assertEqual(cand["tap"]["palette"], cand["ln"]["palette"])

    def test_o2jam_stays_fixed_bitmap_pack_for_preview_and_apply(self):
        notes = {"palette": "Vivid Palette", "tap": "Tap- o2jam", "ln": "LN- o2jam"}
        self.assertIsNone(pn.legacy_studio_draft(notes))
        cand = pn.resolve_preview(self.state, notes)
        self.assertEqual(cand["fixed"]["id"], "fx_o2jam")

    def test_unknown_or_incomplete_legacy_is_not_guessed(self):
        for notes in (None, {}, {"palette": "Pastel Palette", "tap": "Tap- bold", "ln": "LN- unknown"},
                      {"palette": "Unknown Palette", "tap": "Tap- bold", "ln": "LN- square"},
                      {"palette": "Special", "tap": "Custom fixed", "ln": "Custom fixed"}):
            self.assertIsNone(pn.legacy_studio_draft(notes))
            self.assertIsNone(pn.resolve_preview(self.state, notes))

    def test_canonical_draft_and_applied_scheme_use_same_preview_shape(self):
        draft = {"tap_shape": "Tap- round", "ln_shape": "LN- dash", "palette": "pastel"}
        c1 = pn.resolve_preview(self.state, {"studio_draft": draft})
        self.assertEqual((c1["tap"]["shape"]["name"], c1["ln"]["shape"]["name"]), ("Tap- round", "LN- dash"))
        self.assertIsNone(pn.legacy_studio_draft({"studio_draft": draft}))
        # Already-migrated records are never remapped through the legacy table.
        old_looking = {"palette": "Pastel Palette", "tap": "Tap- bold", "ln": "LN- square",
                       "studio": {"tap": "missing", "ln": "missing"}}
        self.assertIsNone(pn.resolve_preview(self.state, old_looking))


if __name__ == "__main__":
    unittest.main()
