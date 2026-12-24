# -*- coding: utf-8 -*-
"""Imported special schemes are copied into the skin, and can be renamed/deleted safely."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from data import note_studio as ns


class FixedSchemeManagement(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="fixed-scheme-test-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name, "skin")
        self.external = Path(self.tmp.name, "external artwork")
        self.root.mkdir()
        self.external.mkdir()
        for kind, base in ns.NOTE_BASE.items():
            (self.external / (base + ".png")).write_bytes(("tap:" + base).encode())
            (self.external / (base + "L.png")).write_bytes(("body:" + base).encode())
        self.entry = ns.import_fixed_from_folder(str(self.root), "Imported Art", str(self.external))
        self.fid = self.entry["id"]

    def test_import_copies_all_art_into_skin_and_does_not_keep_source_path_dependency(self):
        library = self.root / "Custom" / "NoteStudio" / "fixed" / self.fid
        for kind, base in ns.NOTE_BASE.items():
            self.assertEqual((library / (base + ".png")).read_bytes(), ("tap:" + base).encode())
            self.assertEqual((library / (base + "H.png")).read_bytes(), ("tap:" + base).encode())
            self.assertEqual((library / (base + "L.png")).read_bytes(), ("body:" + base).encode())
        saved = ns.all_fixed_schemes(ns.load_state(str(self.root)))
        saved = next(x for x in saved if x["id"] == self.fid)
        self.assertEqual(saved["dir_rel"], "Custom/NoteStudio/fixed/" + self.fid)
        self.assertNotIn(str(self.external), str(saved))
        # The original folder may now disappear; preview reads the skin's copied library.
        for p in self.external.iterdir():
            p.unlink()
        self.external.rmdir()
        preview = ns.preview_overrides(str(self.root), str(Path(self.tmp.name, "preview")), fixed_scheme=saved)
        copied_tap = Path(preview["mania-note1"])
        self.assertEqual(copied_tap.resolve(), (library / "mania-note1.png").resolve())
        self.assertEqual(copied_tap.read_bytes(), b"tap:mania-note1")

    def test_rename_keeps_id_art_and_applied_reference(self):
        state = ns.load_state(str(self.root))
        state["applied"] = {"tap": self.fid, "ln": self.fid, "files": []}
        ns.save_state(str(self.root), state)
        result = ns.rename_fixed_scheme(str(self.root), self.fid, "  Renamed Art  ")
        self.assertEqual((result["id"], result["name"]), (self.fid, "Renamed Art"))
        self.assertTrue((self.root / result["dir_rel"] / "mania-note1.png").is_file())
        state = ns.load_state(str(self.root))
        self.assertEqual(state["applied"]["tap"], self.fid)
        self.assertEqual([f["name"] for f in state["fixed_schemes"]], ["Renamed Art"])

    def test_names_stay_unique_against_builtin_and_other_imports(self):
        with self.assertRaises(ValueError):
            ns.rename_fixed_scheme(str(self.root), self.fid, "   ")
        with self.assertRaises(ValueError):
            ns.rename_fixed_scheme(str(self.root), "fx_missing", "Not allowed")
        builtin = ns.rename_fixed_scheme(str(self.root), "fx_o2jam", "Imported Art")
        self.assertEqual((builtin["id"], builtin["name"], builtin["builtin"]), ("fx_o2jam", "Imported Art (2)", True))
        restored = ns.rename_fixed_scheme(str(self.root), "fx_o2jam", "O2jam style")
        self.assertEqual((restored["id"], restored["name"]), ("fx_o2jam", "O2jam style"))
        self.assertEqual(ns.load_state(str(self.root))["fixed_aliases"], {})
        first = ns.rename_fixed_scheme(str(self.root), self.fid, "O2jam style")
        self.assertEqual(first["name"], "O2jam style (2)")
        second = ns.import_fixed_from_folder(str(self.root), "O2jam style (2)", str(self.external))
        third = ns.import_fixed_from_folder(str(self.root), "O2jam style (2)", str(self.external))
        self.assertEqual([second["name"], third["name"]], ["O2jam style (2) (2)", "O2jam style (2) (3)"])
        renamed = ns.rename_fixed_scheme(str(self.root), second["id"], "O2jam style (2)")
        self.assertEqual(renamed["name"], "O2jam style (2) (2)")

    def test_delete_removes_only_copied_source_and_preserves_rendered_result(self):
        rendered = self.root / ns.RENDER_DIR / self.fid
        rendered.mkdir(parents=True)
        applied_file = rendered / "mania-note1.png"
        applied_file.write_bytes(b"already applied")
        state = ns.load_state(str(self.root))
        state["applied"] = {"tap": self.fid, "ln": self.fid, "files": [ns.RENDER_DIR + "/" + self.fid + "/mania-note1.png"]}
        ns.save_state(str(self.root), state)
        library = self.root / self.entry["dir_rel"]
        self.assertTrue(ns.delete_fixed_scheme(str(self.root), self.fid))
        self.assertFalse(library.exists())
        self.assertEqual(applied_file.read_bytes(), b"already applied")
        state = ns.load_state(str(self.root))
        self.assertEqual(state["fixed_schemes"], [])
        self.assertNotIn("tap", state["applied"])
        self.assertNotIn("ln", state["applied"])
        self.assertEqual(state["applied"]["files"], [ns.RENDER_DIR + "/" + self.fid + "/mania-note1.png"])
        self.assertFalse(ns.delete_fixed_scheme(str(self.root), self.fid))

    def test_builtin_fixed_scheme_can_be_renamed_and_deleted_without_losing_rendered_files(self):
        rendered = self.root / ns.RENDER_DIR / "fx_o2jam"
        rendered.mkdir(parents=True)
        applied_file = rendered / "mania-note1.png"
        applied_file.write_bytes(b"o2jam already applied")
        state = ns.load_state(str(self.root))
        state["applied"] = {"tap": "fx_o2jam", "ln": "fx_o2jam", "files": [ns.RENDER_DIR + "/fx_o2jam/mania-note1.png"]}
        ns.save_state(str(self.root), state)
        renamed = ns.rename_fixed_scheme(str(self.root), "fx_o2jam", "O2jam Neon")
        self.assertEqual((renamed["id"], renamed["name"], renamed["fixed"]), ("fx_o2jam", "O2jam Neon", "o2jam"))
        listing = ns.all_fixed_schemes(ns.load_state(str(self.root)))
        self.assertIn("O2jam Neon", [f["name"] for f in listing])
        self.assertNotIn("O2jam style", [f["name"] for f in listing])
        self.assertEqual(ns.BUILTIN_FIXED["fx_o2jam"]["name"], "O2jam style")
        restored = ns.rename_fixed_scheme(str(self.root), "fx_o2jam", "O2jam style")
        self.assertEqual(restored["name"], "O2jam style")
        ns.rename_fixed_scheme(str(self.root), "fx_o2jam", "O2jam Neon")
        self.assertTrue(ns.delete_fixed_scheme(str(self.root), "fx_o2jam"))
        state = ns.load_state(str(self.root))
        self.assertEqual(state["deleted_builtin_fixed"], ["fx_o2jam"])
        self.assertNotIn("fx_o2jam", [f["id"] for f in ns.all_fixed_schemes(state)])
        self.assertNotIn("tap", state["applied"])
        self.assertNotIn("ln", state["applied"])
        self.assertEqual(applied_file.read_bytes(), b"o2jam already applied")
        self.assertFalse(ns.delete_fixed_scheme(str(self.root), "fx_o2jam"))
        with self.assertRaises(ValueError):
            ns.rename_fixed_scheme(str(self.root), "fx_o2jam", "Back again")
        self.assertFalse(ns.delete_fixed_scheme(str(self.root), "fx_missing"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
