# -*- coding: utf-8 -*-
"""Repair of the legacy polluted 16K Colour1 in preset snapshots and restored skins."""
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from data.preset_apply import sanitize_legacy_column_colours


def section(keys, first, rest=None):
    rest = rest if rest is not None else ["0,0,0,204"] * (keys - 1)
    return "\r\n".join(["   Keys: %d" % keys, "   Colour1: %s" % first]
                       + ["   Colour%d: %s" % (i + 2, v) for i, v in enumerate(rest)])


class LegacyColourRepairTests(unittest.TestCase):
    def test_only_polluted_16k_colour1_is_replaced_and_formatting_is_preserved(self):
        other = section(4, "1,2,3,4", ["5,6,7,8", "5,6,7,8", "1,2,3,4"])
        bad = section(16, "159,255,255,204").replace("Colour1: 159,255,255,204", "Colour1 : 159,255,255,204 // kept")
        tail = "[Colours]\r\nColourLight1: 255,255,255,255 // separate section"
        original = ("\ufeff[General]\r\nName: test\r\n\r\n[MANIA]\r\n" + other + "\r\n\r\n[Mania]\r\n" + bad + "\r\n\r\n" + tail).encode("utf-8")
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "skin.ini"
            p.write_bytes(original)
            res = sanitize_legacy_column_colours(str(p))
            self.assertEqual((res["ok"], res["changed"]), (True, 1))
            repaired = p.read_bytes()
            expected = original.replace(b"159,255,255,204", b"0,0,0,204")
            self.assertEqual(repaired, expected, "only the polluted value may change; BOM/CRLF/comments/spacing stay")
            again = sanitize_legacy_column_colours(str(p))
            self.assertEqual((again["ok"], again["changed"], again["written"]), (True, 0, []))
            self.assertEqual(p.read_bytes(), expected)

    def test_intentional_colours_and_other_key_counts_are_not_touched(self):
        cases = [
            section(16, "159,255,255,204", ["0,0,0,204"] * 14 + ["1,1,1,204"]),
            section(16, "159,255,255,255"),
            section(15, "159,255,255,204"),
        ]
        for body in cases:
            raw = ("[Mania]\r\n" + body + "\r\n").encode("utf-8")
            with tempfile.TemporaryDirectory() as td:
                p = Path(td) / "skin.ini"
                p.write_bytes(raw)
                res = sanitize_legacy_column_colours(str(p))
                self.assertEqual(res["changed"], 0)
                self.assertEqual(p.read_bytes(), raw)

    def test_preset_snapshot_application_sanitizes_the_written_skin(self):
        import skin_customizer as sc
        bad = ("\ufeff[General]\r\nName: old preset\r\n\r\n[Mania]\r\n"
               + section(16, "159,255,255,204") + "\r\n\r\n[Mania]\r\n" + section(4, "0,0,0,204", ["0,0,0,204"] * 3) + "\r\n")
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "preset.ini"
            root = Path(td) / "skin"
            root.mkdir()
            src.write_bytes(bad.encode("utf-8"))
            info = sc.apply_ini_snapshot(str(root), {"name": "old", "file": str(src)})
            self.assertIn("skin.ini", info["written"])
            result = (root / "skin.ini").read_bytes()
            self.assertFalse(b"159,255,255,204" in result, "polluted value survived apply")
            self.assertEqual(result.count(b"0,0,0,204"), 20)
            self.assertIn("[General]\r\nName: old preset".encode("utf-8"), result)
            # The source preset is not silently rewritten during apply; the destination is clean.
            self.assertEqual(src.read_bytes(), bad.encode("utf-8"))

    def test_real_distribution_has_no_polluted_value(self):
        targets = [REPO.parent / "skin.ini"] + [d / "skin.ini" for d in sorted((REPO / "presets").glob("p_*")) if (d / "skin.ini").exists()]
        self.assertEqual(len(targets), 10)
        for p in targets:
            data = p.read_bytes()
            self.assertFalse(b"159,255,255,204" in data, p.parent.name)
            res = sanitize_legacy_column_colours(str(p), dry_run=True)
            self.assertEqual(res["changed"], 0, p.parent.name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
