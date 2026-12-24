# -*- coding: utf-8 -*-
"""Palettes are uniform editable records; shapes keep the built-in/custom distinction."""
import copy
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data import note_studio as ns
from data import tweaks as tw
import skin_customizer as sc

REPO = Path(__file__).resolve().parents[1]


class LegacyStateMigration(unittest.TestCase):
    def test_old_aliases_hidden_flags_migrate_to_ordinary_palette_and_fixed_records(self):
        with tempfile.TemporaryDirectory() as root:
            colors = {k: "#123456ff" for k in ns.COLOR_KEYS}
            tw.save_tweaks(root, {"note_studio": {
                "custom_palettes": {"pal_keep": {"id": "pal_keep", "name": "Nurture", "builtin": False, "outline": "#ffffff", "colors": colors}},
                "palette_aliases": {"pastel": "Nascent"}, "deleted_builtin_palettes": ["vivid"],
                "fixed_schemes": [{"id": "fx_old", "name": "o2jam- dark", "kind": "fixed", "builtin": False, "fixed": "external", "dir_rel": "Custom/NoteStudio/fixed/fx_old", "files": []}],
                "fixed_aliases": {"fx_o2jam": "o2jam- light"}, "deleted_builtin_fixed": [],
                "shape_aliases": {"Tap- light": "Lumen"}, "deleted_builtin_shapes": ["LN- dash"],
            }})
            st = ns.load_state(root)
            self.assertEqual([(p["id"], p["name"]) for p in ns.all_palettes(st)],
                             [("monochrome", "Monochrome"), ("pastel", "Nascent"), ("pal_keep", "Nurture")])
            self.assertTrue(all("builtin" not in p for p in ns.all_palettes(st)))
            self.assertTrue(all("builtin" not in p for p in st["custom_palettes"].values()))
            self.assertEqual([(f["id"], f["name"], f["fixed"]) for f in ns.all_fixed_schemes(st)],
                             [("fx_o2jam", "o2jam- light", "o2jam"), ("fx_old", "o2jam- dark", "external")])
            self.assertTrue(all("builtin" not in f for f in st["fixed_schemes"]))
            self.assertEqual(st["shape_aliases"], {"Tap- light": "Lumen"})
            self.assertEqual(st["deleted_builtin_shapes"], ["LN- dash"])
            for key in ("palette_aliases", "deleted_builtin_palettes", "fixed_aliases", "deleted_builtin_fixed"):
                self.assertNotIn(key, st)
            ns.save_state(root, st)
            raw = tw.load_tweaks(root)["note_studio"]
            for key in ("palette_aliases", "deleted_builtin_palettes", "fixed_aliases", "deleted_builtin_fixed"):
                self.assertNotIn(key, raw)
            self.assertEqual(ns.load_state(root)["custom_palettes"], st["custom_palettes"])
            self.assertEqual(ns.load_state(root)["fixed_schemes"], st["fixed_schemes"])
            self.assertEqual(ns.load_state(root)["shape_aliases"], {"Tap- light": "Lumen"})
            self.assertEqual(ns.load_state(root)["deleted_builtin_shapes"], ["LN- dash"])

    def test_removed_factory_palette_and_o2jam_are_not_resurrected(self):
        with tempfile.TemporaryDirectory() as root:
            tw.save_tweaks(root, {"note_studio": {"deleted_builtin_palettes": ["pastel"], "deleted_builtin_fixed": ["fx_o2jam"]}})
            st = ns.load_state(root)
            self.assertEqual([p["id"] for p in ns.all_palettes(st)], ["monochrome", "vivid"])
            self.assertEqual(ns.all_fixed_schemes(st), [])
            ns.save_state(root, st)
            self.assertEqual([p["id"] for p in ns.all_palettes(ns.load_state(root))], ["monochrome", "vivid"])
            self.assertEqual(ns.all_fixed_schemes(ns.load_state(root)), [])


class PaletteLibraryManagement(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="palette-library-test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name

    def test_default_palette_is_an_ordinary_record_for_edit_rename_delete(self):
        original = copy.deepcopy(ns.FACTORY_PALETTES["pastel"])
        renamed = ns.rename_palette(self.root, "pastel", "My Pastel")
        self.assertEqual((renamed["id"], renamed["name"]), ("pastel", "My Pastel"))
        self.assertEqual(renamed["colors"], original["colors"])
        self.assertNotIn("builtin", renamed)
        edited_colors = {k: "#112233ff" for k in ns.COLOR_KEYS}
        edited = ns.update_custom_palette(self.root, "pastel", edited_colors, outline="#abcdef", outline_pct=6.0)
        self.assertEqual((edited["id"], edited["name"], edited["colors"]["1"], edited["outline"], edited["outline_pct"]),
                         ("pastel", "My Pastel", "#112233ff", "#abcdef", 6.0))
        self.assertNotIn("builtin", edited)
        state = ns.load_state(self.root)
        stored = state["custom_palettes"]["pastel"]
        self.assertEqual((stored["name"], stored["colors"]), ("My Pastel", edited_colors))
        self.assertNotIn("builtin", stored)
        self.assertEqual(ns.palette_by_id(state, "pastel")["name"], "My Pastel")
        self.assertEqual(ns.FACTORY_PALETTES["pastel"], original)
        self.assertTrue(ns.delete_custom_palette(self.root, "pastel"))
        state = ns.load_state(self.root)
        self.assertNotIn("pastel", state["custom_palettes"])
        self.assertNotIn("palette_aliases", state)
        self.assertNotIn("deleted_builtin_palettes", state)
        self.assertNotIn("pastel", [p["id"] for p in ns.all_palettes(state)])
        self.assertIsNone(ns.palette_by_id(state, "pastel"))
        self.assertIsNone(ns.palette_by_name(state, "My Pastel"))
        self.assertEqual([p["id"] for p in ns.all_palettes(state)], ["monochrome", "vivid"])
        self.assertFalse(ns.delete_custom_palette(self.root, "pastel"))
        with self.assertRaises(ValueError):
            ns.rename_palette(self.root, "pastel", "Back")
        self.assertEqual(ns.palette_by_id(state, "vivid")["name"], "Vivid")

    def test_deleting_all_default_palettes_persists_and_frees_names(self):
        for pid in ("monochrome", "pastel", "vivid"):
            self.assertTrue(ns.delete_custom_palette(self.root, pid))
        self.assertEqual(ns.all_palettes(ns.load_state(self.root)), [])
        custom = ns.save_custom_palette(self.root, "Pastel", {k: "#123456ff" for k in ns.COLOR_KEYS})
        self.assertEqual(custom["name"], "Pastel")
        self.assertNotIn("builtin", custom)
        self.assertNotEqual(custom["id"], "pastel")
        state = ns.load_state(self.root)
        self.assertEqual([(p["id"], p["name"]) for p in ns.all_palettes(state)], [(custom["id"], "Pastel")])
        self.assertEqual(ns.palette_by_id(state, "pastel"), ns.palette_by_id(state, "no-such-palette"))
        # An unrelated skin still gets its own copy of the factory defaults.
        fresh = tempfile.mkdtemp(prefix="fresh-palette-library-")
        self.addCleanup(shutil.rmtree, fresh, True)
        self.assertEqual([p["id"] for p in ns.all_palettes(ns.load_state(fresh))], ["monochrome", "pastel", "vivid"])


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
        scheme = ns._make_scheme(self.root, "tap", renamed, ns.FACTORY_PALETTES["pastel"])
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


class PresetCatalogIdentity(unittest.TestCase):
    def test_bundled_presets_are_plain_catalog_records_without_builtin_classification(self):
        presets = sc.load_presets(str(REPO / "presets"))
        self.assertEqual(len(presets), 9)
        for meta in presets:
            self.assertFalse(any(k in meta for k in ("builtin", "is_builtin", "factory", "protected")))
            self.assertIn("id", meta)
            self.assertIn("dir", meta)


if __name__ == "__main__":
    unittest.main(verbosity=2)
