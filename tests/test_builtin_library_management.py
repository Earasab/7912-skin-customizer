# -*- coding: utf-8 -*-
"""Built-in palettes and shapes can be renamed or hidden/deleted like custom entries."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data import note_studio as ns


class BuiltinPaletteManagement(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="builtin-library-test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name

    def test_builtin_rename_alias_survives_and_delete_hides_only_this_library_entry(self):
        original = copy.deepcopy(ns.BUILTIN_PALETTES["pastel"])
        renamed = ns.rename_palette(self.root, "pastel", "My Pastel")
        self.assertEqual((renamed["id"], renamed["name"], renamed["builtin"]), ("pastel", "My Pastel", True))
        self.assertEqual(renamed["colors"], original["colors"])
        self.assertEqual(ns.palette_by_id(ns.load_state(self.root), "pastel")["name"], "My Pastel")
        self.assertTrue(ns.delete_custom_palette(self.root, "pastel"))
        state = ns.load_state(self.root)
        self.assertEqual(state["deleted_builtin_palettes"], ["pastel"])
        self.assertEqual(state["palette_aliases"], {})
        self.assertNotIn("pastel", [p["id"] for p in ns.all_palettes(state)])
        self.assertIsNone(ns.palette_by_id(state, "pastel"))
        self.assertIsNone(ns.palette_by_name(state, "My Pastel"))
        self.assertEqual([p["id"] for p in ns.all_palettes(state)], ["monochrome", "vivid"])
        self.assertEqual(ns.BUILTIN_PALETTES["pastel"], original)
        self.assertFalse(ns.delete_custom_palette(self.root, "pastel"))
        with self.assertRaises(ValueError):
            ns.rename_palette(self.root, "pastel", "Back")
        self.assertEqual(ns.palette_by_id(state, "vivid")["name"], "Vivid")

    def test_deleting_builtin_frees_its_name_and_all_builtins_can_be_removed(self):
        for pid in ("monochrome", "pastel", "vivid"):
            self.assertTrue(ns.delete_custom_palette(self.root, pid))
        self.assertEqual(ns.all_palettes(ns.load_state(self.root)), [])
        custom = ns.save_custom_palette(self.root, "Pastel", {k: "#123456ff" for k in ns.COLOR_KEYS})
        self.assertEqual(custom["name"], "Pastel")
        self.assertFalse(custom["builtin"])
        self.assertNotEqual(custom["id"], "pastel")
        state = ns.load_state(self.root)
        self.assertEqual([(p["id"], p["name"]) for p in ns.all_palettes(state)], [(custom["id"], "Pastel")])
        self.assertEqual(ns.palette_by_id(state, "pastel"), ns.palette_by_id(state, "no-such-palette"))


class BuiltinShapeManagement(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="builtin-shape-test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name

    def test_builtin_tap_and_ln_can_be_renamed_and_restored(self):
        bold = ns.rename_custom_shape(self.root, "Tap- bold", "My Tap")
        self.assertEqual((bold["id"], bold["name"], bold["kind"], bold["builtin"]), ("Tap- bold", "My Tap", "tap", True))
        self.assertEqual(bold["tap_mask"], ns.BUILTIN_SHAPES["Tap- bold"]["tap_mask"])
        state = ns.load_state(self.root)
        self.assertEqual(state["shape_aliases"], {"Tap- bold": "My Tap"})
        self.assertEqual(ns.all_tap_shapes(state)[0]["name"], "My Tap")
        self.assertEqual(ns.shape_by_name(state, "My Tap", "tap")["id"], "Tap- bold")
        self.assertIsNone(ns.shape_by_name(state, "My Tap", "ln"))
        self.assertIsNone(ns.shape_by_name(state, "Tap- bold", "tap"))
        collision = ns.rename_custom_shape(self.root, "Tap- bold", "Tap- light")
        self.assertEqual(collision["name"], "Tap- light (2)")
        restored = ns.rename_custom_shape(self.root, "Tap- bold", "Tap- bold")
        self.assertEqual((restored["id"], restored["name"]), ("Tap- bold", "Tap- bold"))
        self.assertEqual(ns.load_state(self.root)["shape_aliases"], {})
        self.assertEqual(ns.shape_by_name(ns.load_state(self.root), "Tap- bold", "tap")["id"], "Tap- bold")
        nail = ns.rename_custom_shape(self.root, "LN- nail", "My Longer Notes")
        self.assertEqual((nail["id"], nail["name"], nail["kind"]), ("LN- nail", "My Longer Notes", "ln"))
        state = ns.load_state(self.root)
        self.assertEqual(next(s for s in ns.all_ln_shapes(state) if s["id"] == "LN- nail")["name"], "My Longer Notes")
        self.assertIsNone(ns.shape_by_name(state, "LN- nail", "ln"))
        self.assertNotIn("My Longer Notes", [s["name"] for s in ns.all_tap_shapes(state)])
        self.assertEqual(nail["ln_mask"], ns.BUILTIN_SHAPES["LN- nail"]["ln_mask"])

    def test_deleting_builtin_shape_hides_it_without_touching_snapshots_or_other_shapes(self):
        renamed = ns.rename_custom_shape(self.root, "Tap- light", "Lumen")
        scheme = ns._make_scheme(self.root, "tap", renamed, ns.BUILTIN_PALETTES["pastel"])
        self.assertTrue(ns.delete_custom_shape(self.root, "Lumen"))
        state = ns.load_state(self.root)
        self.assertEqual(state["deleted_builtin_shapes"], ["Tap- light"])
        self.assertEqual(state["shape_aliases"], {})
        self.assertNotIn("Tap- light", [s["id"] for s in ns.all_tap_shapes(state)])
        self.assertIsNone(ns.shape_by_name(state, "Lumen", "tap"))
        self.assertIsNone(ns.shape_by_name(state, "Tap- light", "tap"))
        self.assertIsNotNone(ns.shape_by_name(state, "Tap- light (Separated)", "tap"))
        self.assertIn(scheme["id"], [s["id"] for s in state["schemes"]])
        self.assertEqual(ns.BUILTIN_SHAPES["Tap- light"]["tap_mask"], "tap_light.png")
        self.assertFalse(ns.delete_custom_shape(self.root, "Tap- light"))
        with self.assertRaises(ValueError):
            ns.rename_custom_shape(self.root, "Tap- light", "Back again")

    def test_every_builtin_shape_can_be_deleted_leaving_empty_libraries(self):
        for name in ns.BUILTIN_TAP_SHAPES:
            self.assertTrue(ns.delete_custom_shape(self.root, name), name)
        for name in ns.BUILTIN_LN_SHAPES:
            self.assertTrue(ns.delete_custom_shape(self.root, name), name)
        state = ns.load_state(self.root)
        self.assertEqual(ns.all_tap_shapes(state), [])
        self.assertEqual(ns.all_ln_shapes(state), [])
        self.assertEqual(len(state["deleted_builtin_shapes"]), len(ns.BUILTIN_SHAPES))
        self.assertEqual(len(ns.BUILTIN_SHAPES), len(ns.BUILTIN_TAP_SHAPES) + len(ns.BUILTIN_LN_SHAPES))


if __name__ == "__main__":
    unittest.main(verbosity=2)
