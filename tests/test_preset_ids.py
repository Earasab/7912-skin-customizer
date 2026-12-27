# -*- coding: utf-8 -*-
"""Preset identity/deletion follows the listed folder, not untrusted preset.json fields."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import skin_customizer as sc


def make_preset(presets, folder, pid, cover=None):
    d = presets / folder
    d.mkdir()
    meta = {"id": pid, "name": folder, "created": "2026-01-01T00:00:00"}
    if cover is not None:
        meta["cover"] = cover
    (d / "preset.json").write_text(json.dumps(meta), encoding="utf-8")
    return d


class PresetIds(unittest.TestCase):
    def test_copy_is_its_own_id_and_delete_leaves_original_and_outside_files(self):
        with tempfile.TemporaryDirectory(prefix="preset-ids-") as td:
            base = Path(td)
            presets = base / "presets"
            presets.mkdir()
            original = make_preset(presets, "p_original", "p_original")
            copy = make_preset(presets, "p_original - copy", "p_original", "../victim.txt")
            victim = base / "victim.txt"
            victim.write_text("keep", encoding="utf-8")

            loaded = {Path(m["dir"]).name: m for m in sc.load_presets(str(presets))}
            self.assertEqual(loaded["p_original"]["id"], "p_original")
            self.assertEqual(loaded["p_original - copy"]["id"], "p_original - copy")
            self.assertIsNone(loaded["p_original - copy"]["cover"])
            self.assertIsNone(loaded["p_original - copy"]["cover_path"])

            self.assertTrue(sc.delete_preset(str(presets), loaded["p_original - copy"]["id"]))
            self.assertFalse(copy.exists())
            self.assertTrue(original.exists())
            self.assertTrue(victim.exists())

    def test_unsafe_ids_are_rejected_and_edit_cannot_escape(self):
        with tempfile.TemporaryDirectory(prefix="preset-ids-bad-") as td:
            base = Path(td)
            presets = base / "presets"
            presets.mkdir()
            victim = base / "victim"
            victim.mkdir()
            (victim / "keep.txt").write_text("keep", encoding="utf-8")

            for bad in ("../victim", "..\\victim", str(victim), "p_ok/../victim", "..", ".", ""):
                self.assertFalse(sc.delete_preset(str(presets), bad), bad)
            self.assertFalse(sc.delete_preset(str(presets), "missing"))
            self.assertTrue((victim / "keep.txt").is_file())
            with self.assertRaises(FileNotFoundError):
                sc.edit_preset(str(presets), "../victim", "name", "", None, "keep", None, None, None, None)

    def test_replacing_cover_never_deletes_a_file_outside_the_preset(self):
        with tempfile.TemporaryDirectory(prefix="preset-cover-") as td:
            base = Path(td)
            presets = base / "presets"
            presets.mkdir()
            pdir = make_preset(presets, "p_cover", "p_cover", "../victim.txt")
            victim = base / "victim.txt"
            victim.write_text("keep", encoding="utf-8")
            new_cover = base / "new_cover.png"
            new_cover.write_bytes(b"not an image, just a cover source for copy2")

            sc.edit_preset(str(presets), "p_cover", "named", "", None, "keep", None, None, None, str(new_cover))

            self.assertTrue(victim.is_file())
            self.assertEqual(victim.read_text(encoding="utf-8"), "keep")
            self.assertTrue((pdir / "cover.png").is_file())
            saved = json.loads((pdir / "preset.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["cover"], "cover.png")


if __name__ == "__main__":
    unittest.main(verbosity=2)
