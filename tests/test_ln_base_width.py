# -*- coding: utf-8 -*-
"""Draft LN widths follow the newly selected base instead of inheriting a fat applied body."""
from pathlib import Path
import sys
import unittest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from data import note_designer_ui as nd
from data import note_studio as ns


class Value:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value
        owner = getattr(self, "owner", None)
        if owner is not None:
            owner._on_ln_base_changed()


class FakeTweaks:
    def __init__(self):
        self._note_controls = {k: {"color": "#ffffff", "width": 94.0, "opacity": 100.0} for k in ("1L", "2L", "SL")}
        self._note_defaults = {k: dict(v) for k, v in self._note_controls.items()}
        self._note_cell = "1"
        self.events = []

    def _note_commit(self, refresh_hint=True):
        self.events.append("commit")

    def _note_sync_widgets(self):
        self.events.append("sync")

    def _note_preview_refresh(self):
        self.events.append("preview")


class ThinLnDrafts(unittest.TestCase):
    def setUp(self):
        self.tw = FakeTweaks()
        self.d = object.__new__(nd.NoteDesignerTab)
        self.d.tw = self.tw
        self.d.ln_base = Value("LN- square")
        self.d.ln_base.owner = self.d
        self.d._last_ln_base = "LN- square"

    def widths(self):
        return [self.tw._note_controls[k]["width"] for k in ("1L", "2L", "SL")]

    def test_every_base_resets_all_three_cells_to_its_natural_width(self):
        # Initial square keeps the loaded draft widths until the user actually changes base.
        self.assertEqual(self.widths(), [94.0] * 3)
        for base in ns.LN_BASE_CHOICES:
            if base == "LN- square":
                continue
            self.d.ln_base.set(base)
            natural = float(ns.BUILTIN_SHAPES[base]["width"])
            self.assertEqual(self.widths(), [natural, natural, natural], base)
            self.assertEqual(self.d._last_ln_base, base)
        self.d.ln_base.set("LN- square")
        self.assertEqual(self.widths(), [95.24] * 3)

    def test_thin_bases_produce_thin_preview_and_saved_shape(self):
        for base, expected in (("LN- line", 14.06), ("LN- dash", 13.28)):
            self.d.ln_base.set(base)
            desc = ns._ln_desc_from_controls("Draft", self.tw._note_controls, base, True, 0.0)
            self.assertEqual(desc["ln_base"], base)
            self.assertEqual(desc["widths"], {"1": expected, "2": expected, "S": expected})
            im = ns.render_ln_body(desc, {"colors": {k: "#ffffffff" for k in ns.COLOR_KEYS}}, "1")
            visible = im.getchannel("A").getbbox()
            self.assertLessEqual(visible[2] - visible[0], 35, base)
            builtin = ns.render_ln_body(ns.BUILTIN_SHAPES[base], {"colors": {k: "#ffffffff" for k in ns.COLOR_KEYS}}, "1")
            self.assertEqual(im.tobytes(), builtin.tobytes(), base)

    def test_reapplying_same_base_and_manual_width_are_preserved(self):
        self.d.ln_base.set("LN- line")
        self.tw._note_controls["2L"]["width"] = 25.0
        self.tw._note_controls["1L"]["width"] = 18.0
        self.tw.events.clear()
        self.d.ln_base.set("LN- line")
        self.assertEqual(self.widths(), [18.0, 25.0, 14.06])
        self.assertEqual(self.tw.events, ["preview"])

    def test_selected_body_slider_is_synchronized_immediately(self):
        self.tw._note_cell = "SL"
        self.d.ln_base.set("LN- dash")
        self.assertEqual(self.widths(), [13.28] * 3)
        self.assertEqual(self.tw.events, ["commit", "sync"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
