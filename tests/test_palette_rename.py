# -*- coding: utf-8 -*-
"""Renaming a custom palette updates only its generated scheme labels, never references."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data import note_studio as ns


class PaletteRename(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        green = {k: "#a3f5b1ff" for k in ns.COLOR_KEYS}
        blue = {k: "#80bfffff" for k in ns.COLOR_KEYS}
        self.pal = ns.save_custom_palette(self.root, "Nurture", green, outline_pct=2.0)
        self.other = ns.save_custom_palette(self.root, "Ocean", blue)
        ns._make_scheme(self.root, "tap", {"name": "Tap- circle"}, self.pal)
        ns._make_scheme(self.root, "ln", {"name": "LN- circle"}, self.pal)
        ns._make_scheme(self.root, "tap", {"name": "Tap- circle"}, self.other)
        # Simulate schemes written before palette_id existed.
        state = ns.load_state(self.root)
        for scheme in state["schemes"]:
            scheme.pop("palette_id", None)
        state["schemes"][1]["name"] = "Palette - LN- circle"
        ns.save_state(self.root, state)

    def tearDown(self):
        self.tmp.cleanup()

    def test_rename_updates_related_labels_and_keeps_ids_and_colors(self):
        before = ns.load_state(self.root)
        old_ids = {k: v["id"] for k, v in before["custom_palettes"].items()}
        renamed = ns.rename_custom_palette(self.root, self.pal["id"], "Nascent")
        self.assertEqual(renamed["id"], old_ids[self.pal["id"]])
        self.assertEqual(renamed["colors"], self.pal["colors"])
        state = ns.load_state(self.root)
        self.assertEqual([s["name"] for s in state["schemes"]],
                         ["Nascent - Tap- circle", "Nascent - LN- circle", "Ocean - Tap- circle"])
        self.assertEqual({k: v["id"] for k, v in state["custom_palettes"].items()}, old_ids)
        self.assertEqual(ns.palette_by_id(state, renamed["id"])["name"], "Nascent")
        self.assertIsNotNone(ns.shape_by_name(state, "Tap- circle", "tap"))

    def test_colliding_name_gets_unique_suffix_without_touching_other_palette(self):
        ns.rename_custom_palette(self.root, self.pal["id"], "Nascent")
        result = ns.rename_custom_palette(self.root, self.other["id"], "Nascent")
        self.assertEqual(result["name"], "Nascent (2)")
        names = [s["name"] for s in ns.load_state(self.root)["schemes"]]
        self.assertEqual(names, ["Nascent - Tap- circle", "Nascent - LN- circle", "Nascent (2) - Tap- circle"])

    def test_new_scheme_after_rename_uses_new_name_and_stable_palette_id(self):
        ns.rename_custom_palette(self.root, self.pal["id"], "Nascent")
        pal = ns.palette_by_id(ns.load_state(self.root), self.pal["id"])
        added = ns._make_scheme(self.root, "ln", {"name": "LN- nail"}, pal)
        self.assertEqual(added["name"], "Nascent - LN- nail")
        self.assertEqual(added["palette_id"], self.pal["id"])
        self.assertEqual(added["palette"], self.pal_control_snapshot(pal))

    @staticmethod
    def pal_control_snapshot(pal):
        return ns.palette_paint_snapshot(pal)


if __name__ == "__main__":
    unittest.main()
